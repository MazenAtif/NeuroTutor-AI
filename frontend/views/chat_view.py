import streamlit as st
from services.api_client import api


def chat(root, tid, did, filename):
    url = root + "/conversations/" + tid
    st.title("Study room")
    if did is None:
        st.caption("Say hi or ask what I can do. Upload a PDF for study questions.")
    else:
        st.caption("Active lecture · " + filename)
    messages = api(url+"/messages")
    key = "turn_" + tid
    last = st.session_state.get(key, {})
    quiz = last.get("quiz")
    for m in messages:
        with st.chat_message(m["role"]):
            st.markdown(m["content"])
            if m["intent"] and m["confidence"] is not None:
                st.caption(f"{m['intent'].title()} · Classifier confidence {m['confidence']:.1%}")
            if m["sources"]:
                with st.expander("Lecture sources"):
                    for n, src in enumerate(m["sources"], 1):
                        st.text(f"[S{n}] {src['file_name']} · Page {src['page_number']}")
    feedback = last.get("feedback")
    if feedback:
        correct = "ABCD"[feedback["correct_index"]]
        show = st.success if feedback["correct"] else st.warning
        show(f"Previous answer · Correct option {correct}. {feedback['explanation']}")
    if quiz:
        st.progress((quiz["number"]-1)/quiz["total"],
                    text=f"Question {quiz['number']} of {quiz['total']} · {quiz['difficulty']}")
        if last["doc"] != did:
            st.info("Your active quiz continues on its original lecture.")
        for i, col in enumerate(st.columns(4)):
            if col.button("ABCD"[i], key=f"{tid}-{len(messages)}-{i}", use_container_width=True):
                with st.spinner("Grading your answer..."):
                    reply = api(url+"/choice", {"document_id":last["doc"], "choice":i})
                st.session_state[key] = dict(reply, doc=last["doc"])
                st.rerun()
        return
    if last.get("quiz_id"):
        st.success("Quiz saved. Open Quiz history to review your answers.")
    if did is not None:
        size = st.number_input("Questions per quiz", 1, 30, 3, key="size_"+tid)
        a,b,c = st.columns(3)
    else:
        size = None
    prompt = None
    if did and a.button("Summarize lecture", use_container_width=True):
        prompt = "Summarize this lecture"
    if did and b.button("Start quiz", use_container_width=True):
        prompt = "Quiz me on this lecture"
    if did and c.button("Compare CNN and RNN", use_container_width=True):
        prompt = "Compare CNN and RNN"
    text = st.chat_input("Say hi or ask about your lecture") or prompt
    if text and text.strip():
        with st.chat_message("user"):
            st.write(text)
        with st.spinner("Thinking..."):
            reply = api(url+"/ask", {"document_id":did, "question":text, "quiz_size":size})
        st.session_state[key] = dict(reply, doc=did)
        st.rerun()
