from __future__ import annotations
from typing import Callable, Optional, Protocol
from mode import Mode

class Scheduler(Protocol):
    def call_later(self, ms: int, fn: Callable[[], None]) -> object: ...
    def cancel(self, handle: object) -> None: ...
    def now(self) -> float: ...

class PomodoroEngine:
    def __init__(self, scheduler):
        self._sched = scheduler
        self._work_s = int(Mode.POMODORO.minutes * 60)
        self._break_s = int(Mode.BREAK.minutes * 60)
        self._mode: Optional[Mode] = None
        self._deadline_ts: Optional[float] = None
        self._tick_handle: Optional[object] = None
        self._done_handle: Optional[object] = None
        self._action_full: str = ""
        self._paused_remaining: Optional[int] = None
        self.on_tick: Optional[Callable[[Mode, int], None]] = None
        self.on_started: Optional[Callable[[Mode, int], None]] = None
        self.on_completed: Optional[Callable[[Mode], None]] = None
        self.on_stopped: Optional[Callable[[Optional[Mode]], None]] = None

    def set_action(self, text: str) -> None:
        self._action_full = text or ""

    @property
    def action(self) -> str:
        return self._action_full

    @property
    def mode(self) -> Optional[Mode]:
        return self._mode

    @property
    def is_running(self) -> bool:
        return self._mode is not None and self._deadline_ts is not None

    @property
    def is_paused(self) -> bool:
        return self._paused_remaining is not None

    def remaining(self) -> int:
        if self.is_paused and self._paused_remaining is not None:
            return self._paused_remaining
        if not self.is_running: return 0
        return max(0, int(self._deadline_ts - self._sched.now()))

    def start(self, mode, minutes=None):
        seconds = (minutes if minutes is not None else mode.minutes) * 60
        self._start(mode, seconds)

    def stop(self) -> None:
        prev = self._mode
        self._clear_handles()
        self._mode = None
        self._deadline_ts = None
        self._paused_remaining = None
        if self.on_stopped:
            self.on_stopped()

    def pause(self) -> None:
        if not self.is_running or self.is_paused:
            return
        self._paused_remaining = self.remaining()
        self._clear_handles()
        self._emit_tick()

    def resume(self) -> None:
        if not self.is_paused or self._mode is None:
            return
        remaining = self._paused_remaining
        self._paused_remaining = None
        if remaining is not None and remaining > 0:
            self._deadline_ts = self._sched.now() + remaining
            self._done_handle = self._sched.call_later(remaining * 1000, self._on_done)
            self._schedule_next_tick()

    def _start(self, mode: Mode, total_seconds: int) -> None:
        total_seconds = max(1, int(total_seconds))
        self._clear_handles()
        self._mode = mode
        self._deadline_ts = self._sched.now() + total_seconds
        self._paused_remaining = None
        self._done_handle = self._sched.call_later(total_seconds * 1000, self._on_done)
        self._schedule_next_tick()
        if self.on_started:
            self.on_started(mode, total_seconds)

    def _schedule_next_tick(self) -> None:
        self._emit_tick()
        self._tick_handle = self._sched.call_later(1000, self._schedule_next_tick)

    def _emit_tick(self):
        if self.is_paused:
            if self._paused_remaining is not None and self._mode is not None:
                if self.on_tick:
                    self.on_tick(self._mode, self._paused_remaining)
            return
        if self._deadline_ts is None or self._mode is None: return
        remaining = max(0, int(self._deadline_ts - self._sched.now()))
        if self.on_tick:
            self.on_tick(self._mode, remaining)

    def _on_done(self) -> None:
        mode = self._mode
        self._clear_handles()
        self._mode = None
        self._deadline_ts = None
        if self.on_completed and mode is not None:
            self.on_completed(mode)

    def _clear_handles(self) -> None:
        if self._tick_handle is not None:
            self._sched.cancel(self._tick_handle)
            self._tick_handle = None
        if self._done_handle is not None:
            self._sched.cancel(self._done_handle)
            self._done_handle = None
