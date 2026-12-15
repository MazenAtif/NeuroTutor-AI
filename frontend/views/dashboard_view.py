import streamlit as st
from services.api_client import api


def dashboard(root):
    d = api(root+"/dashboard")
    stats = d["quiz_statistics"]
    st.title("Learning dashboard")
    st.caption(d["student_name"] + " · All lectures")
    a,b,c,dcol = st.columns(4)
    a.metric("Lectures", d["total_documents"])
    b.metric("Conversations", d["total_conversations"])
    c.metric("Completed quizzes", stats["total_quizzes"])
    dcol.metric("Accuracy", f"{stats['accuracy']:.1f}%")
    if not stats["total_questions"]:
        st.info("Complete a quiz in Study to see your progress.")
        return
    st.subheader("All questions")
    st.progress(stats["accuracy"]/100, text=f"{stats['correct_answers']} correct · {stats['wrong_answers']} incorrect")
    st.subheader("Latest quizzes")
    for q in d["recent_quizzes"]:
        with st.container(border=True):
            st.write(q["topic"])
            st.progress(q["percentage"]/100, text=f"{q['score']}/{q['total_questions']} · {q['percentage']}%")
