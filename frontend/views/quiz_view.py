import streamlit as st
from services.api_client import api


def review(root):
    st.title("Quiz history")
    quizzes = {q["id"]:q for q in api(root+"/quizzes")}
    if not quizzes:
        st.info("Start a quiz in Study. Completed quizzes appear here.")
        return
    qid = st.selectbox("Completed quiz", list(quizzes),
        format_func=lambda i:f"#{i} · {quizzes[i]['topic']} · {quizzes[i]['percentage']}%")
    quiz = api(f"{root}/quizzes/{qid}")
    st.subheader(f"{quiz['score']} of {quiz['total_questions']} correct")
    for row in quiz["answers"]:
        with st.container(border=True):
            st.write(f"{row['question_number']}. {row['question']}")
            options = row["options"]
            show = st.success if row["is_correct"] else st.error
            show("Your answer · " + options[row["selected_index"]])
            if not row["is_correct"]:
                st.success("Correct answer · " + options[row["correct_index"]])
            st.write(row["explanation"])
            st.caption(f"{row['difficulty']} · {row['file_name']} · Page {row['page_number']}")
