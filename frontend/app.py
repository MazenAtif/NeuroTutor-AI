import streamlit as st
from services.api_client import api, APIError
from views.chat_view import chat
from views.dashboard_view import dashboard
from views.quiz_view import review

st.set_page_config(page_title="NeuroTutor AI", page_icon="🎓", layout="wide")
st.markdown("""<style>
.block-container{max-width:1080px;padding-top:3rem}
[data-testid="stMetric"]{border:1px solid #8899aa44;border-radius:14px;padding:16px}
[data-testid="stSidebar"]{border-right:1px solid #8899aa33}
h1,h2,h3{letter-spacing:-.025em}
</style>""", unsafe_allow_html=True)


def main():
    with st.sidebar:
        st.title("🎓 NeuroTutor")
        st.caption("PERSONAL STUDY SPACE")
        students = {s["id"]:s["name"] for s in api("/students")}
        with st.expander("Create a profile", expanded=not students):
            with st.form("create"):
                name = st.text_input("Student name", max_chars=100)
                if st.form_submit_button("Create") and name.strip():
                    student = api("/students", {"name":name})
                    st.session_state.profile = student["id"]
                    st.rerun()
        if not students:
            st.info("Create a profile to begin.")
            return
        sid = st.selectbox("Profile", list(students), key="profile",
                           format_func=lambda i:f"{students[i]} · {i}")
        root = f"/students/{sid}"
        page = st.radio("Workspace", ["Study", "Quiz history", "Dashboard"])
        st.divider()
        if page == "Study":
            docs = {d["id"]:d for d in api(root+"/documents")}
            with st.expander("Upload lecture", expanded=not docs):
                pdf = st.file_uploader("English PDF · up to 32 MiB", type="pdf")
                if st.button("Index lecture", disabled=pdf is None):
                    with st.spinner("Reading and indexing pages..."):
                        doc = api(root+"/documents", file=pdf)
                    st.session_state[f"doc{sid}"] = doc["id"]
                    st.rerun()
            did = None
            d = {"file_name": "New conversation"}
            if docs:
                did = st.selectbox("Lecture", list(docs), key=f"doc{sid}",
                                   format_func=lambda i:docs[i]["file_name"])
                d = docs[did]
                st.caption(f"{d['total_pages']} pages · {d['total_chunks']} chunks")
            threads = {c["thread_id"]:c["title"] for c in api(root+"/conversations")}
            if st.button("＋ New conversation", use_container_width=True) or not threads:
                c = api(root+"/conversations", {"title":d["file_name"][:180]})
                st.session_state[f"thread{sid}"] = c["thread_id"]
                st.rerun()
            tid = st.selectbox("Conversation", list(threads), key=f"thread{sid}",
                               format_func=lambda t:threads[t]+" · "+t[:5])
        st.caption("Local workspace · Ollama + Qdrant")
    if page == "Dashboard":
        dashboard(root)
    elif page == "Quiz history":
        review(root)
    else:
        chat(root, tid, did, d["file_name"])


try:
    main()
except APIError as error:
    st.error(str(error))
    st.button("Refresh")
