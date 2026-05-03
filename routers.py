from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session
from database import get_db
from models import Answer, Question, Quiz, Session as GameSession
from schemas import *

router = APIRouter()

@router.get("/quizzes", response_model=list[QuizCard])
def get_quizzes(db: Session=Depends(get_db)):
    quizzes = db.query(Quiz).all()
    result = []
    for quiz in quizzes:
        result.append(QuizCard(
            id=quiz.id,
            title=quiz.title,
            description=quiz.description,
            author=quiz.author,
            created_at=quiz.created_at,
            question_count=len(quiz.questions)
        ))
    return result

@router.post("/quizzes", response_model=QuizRead, status_code=201)
def create_quiz(data: QuizCreate, db: Session=Depends(get_db)):
    quiz = Quiz(title=data.title, description=data.description, author=data.author)
    db.add(quiz)
    db.flush()
    
    for q_data in data.questions:
        question = Question(quiz_id=quiz.id, text=q_data.text, order=q_data.order)
        db.add(question)
        db.flush()
        
        correct_count = sum(1 for a in q_data.answers if a.is_correct)
        if correct_count == 0:
            raise HTTPException(status_code=400, detail=f"У вопроса {q_data.text} не выбран правильный ответ")
    
        for a_data in q_data.answers:
            answer = Answer(question_id=question.id, text=a_data.text, is_correct=a_data.is_correct)
            db.add(answer)
            
    db.commit()
    db.refresh(quiz)
    return quiz

@router.get("/quizzes/{quiz_id}", response_model=QuizPublic)
def get_quiz(quiz_id: int, db: Session=Depends(get_db)):
    quiz = db.get(Quiz, quiz_id)
    if not quiz:
        raise HTTPException(status_code=404, detail="quiz not found")
    return quiz


@router.get("/quizzes/{quiz_id}/full", response_model=QuizRead)
def get_quiz_full(quiz_id: int, db: Session=Depends(get_db)):
    quiz = db.get(Quiz, quiz_id)
    if not quiz:
        raise HTTPException(status_code=404, detail="quiz not found")
    return quiz
    
    
@router.delete("/quizzes/{quiz_id}", status_code=204)
def delete_quiz(quiz_id: int, db: Session=Depends(get_db)):
    quiz = db.get(Quiz, quiz_id)
    if not quiz:
        raise HTTPException(status_code=404, detail="quiz not found")
    db.delete(quiz)
    db.commit()
        
        
    
@router.post("/quizzes/{quiz_id}/sessions", response_model=SessionRead, status_code=201)
def start_session(quiz_id: int, data: SessionCreate, db: Session=Depends(get_db)):
    quiz = db.get(Quiz, quiz_id)
    if not quiz:
        raise HTTPException(status_code=404, detail="quiz not found")
    session = GameSession(quiz_id=quiz_id, player_name=data.player_name, score=0)
    db.add(session)
    db.commit()
    db.refresh(session)
    return session



@router.get("/session/{session_id}", response_model=SessionRead)
def get_session(session_id: int, db: Session=Depends(get_db)):
    session = db.get(GameSession, session_id)
    if not session:
        raise HTTPException(status_code=404, detail="session not found")
    return session


@router.post("/session/{session_id}/answer", response_model=AnswerResult)
def submit_answer(session_id: int, data: AnswerSubmit, db: Session=Depends(get_db)):
    session = db.get(GameSession, session_id)
    if not session:
        raise HTTPException(status_code=404, detail="session not found")
    question = db.get(Question, data.question_id)
    if not question or question.quiz_id != session.quiz_id:
        raise HTTPException(status_code=404, detail="question not found")
    answer = db.get(Answer, data.answer_id)
    if not answer or answer.question_id != data.question_id:
        raise HTTPException(status_code=404, detail="answer not found")

    correct_answer = next(a for a in question.answers if a.is_correct)
    points = 0
    if answer.is_correct:
        points = 1
        session.score += 1
        db.commit()
        
    return AnswerResult(
        correct=answer.is_correct,
        correct_answer_id=correct_answer.id,
        points_earned=points
    )
    

