"""기간의 상태와 표시 문구. 입력은 "YYYY-MM-DD" 또는 "YYYY-MM-DD HH:MM"."""
from datetime import datetime, time

WEEKDAYS = "월화수목금토일"


def _parse(value):
    has_time = len(value) > 10
    return datetime.fromisoformat(value), has_time


def _label(moment, has_time):
    text = f"{moment.year}년 {moment.month}월 {moment.day}일({WEEKDAYS[moment.weekday()]})"
    return f"{text} {moment:%H:%M}" if has_time else text


def period_status(start: str, end: str, now: datetime) -> str:
    """"예정", "진행 중", "오늘 마감", "지남" 중 하나. 마감 시각 정각까지는 진행 중이다."""
    begin, _ = _parse(start)
    finish, has_time = _parse(end)
    if not has_time:
        finish = datetime.combine(finish.date(), time.max)
    if now < begin:
        return "예정"
    if now > finish:
        return "지남"
    return "오늘 마감" if now.date() == finish.date() else "진행 중"


def describe_period(start: str, end: str, now: datetime) -> dict:
    begin, begin_has_time = _parse(start)
    finish, has_time = _parse(end)
    deadline = f"{_label(finish, has_time)}까지"
    return {"start": _label(begin, begin_has_time), "end": deadline,
            "status": period_status(start, end, now)}
