from datetime import datetime
from typing import Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.exam.dao import ExamDAO
from app.modules.exam.models import Exam
from app.modules.exam.schemas import StartExamResponse, ExamQuestionItem


SUBJECT_LABELS = {"ds": "数据结构", "co": "计算机组成原理", "os": "操作系统", "cn": "计算机网络"}


class ExamService:
    def __init__(self, db: AsyncSession):
        self.dao = ExamDAO(db)

    async def start_exam(
        self,
        user_id: int,
        year: Optional[int] = None,
        subject: Optional[str] = None,
        question_count: int = 47,
        time_limit_minutes: int = 180,
    ) -> StartExamResponse:
        # 生成标题
        if year:
            title = f"{year}年408真题"
        elif subject:
            title = f"{SUBJECT_LABELS.get(subject, subject)}模拟练习"
        else:
            title = "408全科模拟卷"

        # 创建考试记录
        exam = Exam(
            user_id=user_id,
            year=year,
            subject=subject,
            title=title,
            time_limit_minutes=time_limit_minutes,
            started_at=datetime.now(),
        )
        exam = await self.dao.create_exam(exam)

        # 获取题目（按套卷顺序），使用请求的 question_count
        questions = await self.dao.get_questions_for_exam(year=year, subject=subject, limit=question_count)

        # 如果没有题目，返回空考试
        q_items = [
            ExamQuestionItem(question_id=q.id, order=i + 1, score=q.score)
            for i, q in enumerate(questions)
        ]

        return StartExamResponse(
            exam_id=exam.id,
            title=title,
            questions=q_items,
            total_questions=len(q_items),
            time_limit_minutes=time_limit_minutes,
        )

    async def submit_exam(
        self,
        exam_id: int,
        answers: dict[int, str],
        submitted_at: datetime | None = None,
        user_id: int | None = None,
    ) -> dict:
        """
        提交考试，自动判分。
        answers: {question_id: user_answer}
        submitted_at: 前端传来的提交时间（用于校验是否超时）
        user_id: 当前登录用户，用于归属校验（防止越权提交他人试卷）
        """
        exam = await self.dao.get_exam(exam_id)
        if not exam:
            return {"error": "考试不存在"}
        if user_id is not None and exam.user_id != user_id:
            return {"error": "无权操作该试卷"}
        if exam.is_completed:
            return {"error": "试卷已提交，不可重复交卷"}

        # 防作弊校验：检查是否超时
        if submitted_at and exam.started_at:
            elapsed_sec = (submitted_at - exam.started_at.replace(tzinfo=submitted_at.tzinfo)).total_seconds()
            limit_sec = exam.time_limit_minutes * 60
            if elapsed_sec > limit_sec + 60:  # 容忍 60s 网络延迟
                return {"error": "答题超时，已自动交卷"}

        questions = await self.dao.get_questions_for_exam(
            year=exam.year, subject=exam.subject, limit=100
        )
        total_score = 0
        details = []
        for q in questions:
            user_ans = answers.get(q.id, "").strip().upper()
            correct = q.answer.strip().upper()
            is_correct = user_ans == correct
            score = q.score if is_correct else 0
            total_score += score
            details.append({
                "question_id": q.id,
                "order": details.__len__() + 1,
                "is_correct": is_correct,
                "score": score,
                "max_score": q.score,
            })

        await self.dao.update_score(exam_id, total_score)

        # 注：积分改由 AI 在对话里自主给，这里不自动入账

        return {
            "exam_id": exam_id,
            "total_score": total_score,
            "max_score": sum(d["max_score"] for d in details),
            "details": details,
        }
