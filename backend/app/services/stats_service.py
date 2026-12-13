from collections import Counter
from datetime import date, datetime, timedelta, timezone

from app.schemas.library import ScorePoint, Stats, TopicAverage


def _averages(sessions: list[dict], key: str) -> list[TopicAverage]:
    groups: dict[str, list[int]] = {}
    for s in sessions:
        groups.setdefault(s[key], []).append(s["report"].score)
    return [
        TopicAverage(name=name, average=round(sum(v) / len(v)), count=len(v))
        for name, v in groups.items()
    ]


def streak(days: set[date], today: date) -> int:
    """Consecutive days of practice ending today or yesterday (UTC)."""
    day = today if today in days else today - timedelta(days=1)
    count = 0
    while day in days:
        count += 1
        day -= timedelta(days=1)
    return count


def build_stats(sessions: list[dict], pass_score: int) -> Stats:
    """`sessions` is newest first."""
    done = [s for s in sessions if s["report"] is not None]
    scores = [s["report"].score for s in done]
    days = {datetime.fromisoformat(s["created_at"]).date() for s in sessions if s["answers"]}
    weak = Counter(t for s in done for t in s["report"].revise_topics)
    return Stats(
        total_sessions=len(sessions),
        completed=len(done),
        questions_answered=sum(len(s["answers"]) for s in sessions),
        average_score=round(sum(scores) / len(scores)) if scores else None,
        best_score=max(scores) if scores else None,
        pass_rate=round(100 * sum(x >= pass_score for x in scores) / len(scores)) if scores else None,
        streak_days=streak(days, datetime.now(timezone.utc).date()),
        trend=[
            ScorePoint(
                session_id=s["id"], topic=s["topic"], score=s["report"].score,
                created_at=s["created_at"],
            )
            for s in reversed(done[:20])
        ],
        by_topic=_averages(done, "topic"),
        by_difficulty=_averages(done, "difficulty"),
        revise_topics=[t for t, _ in weak.most_common(8)],
    )
