import re
import streamlit as st
from groq import Groq
from youtube_transcript_api import YouTubeTranscriptApi

st.title("🎬 YouTube Video Summarizer")

api_key = st.secrets["GROQ_API_KEY"]


def get_transcript(url):
    match = re.search(r"(?:v=|youtu\.be/|shorts/|live/|embed/)([\w-]{11})", url)
    if not match:
        raise ValueError("That doesn't look like a YouTube link.")
    transcripts = YouTubeTranscriptApi().list(match.group(1))
    captions = next(iter(transcripts)).fetch()
    return " ".join(line.text for line in captions)


def ask_groq(messages):
    client = Groq(api_key=api_key)
    response = client.chat.completions.create(
        model="openai/gpt-oss-120b",
        messages=messages,
        reasoning_effort="low",
        max_completion_tokens=1500,
    )
    return response.choices[0].message.content


url = st.text_input("YouTube link")
pasted = st.text_area("Or paste the transcript here")

if st.button("Summarize"):
    if not url and not pasted:
        st.warning("Add a link or a transcript.")
    else:
        try:
            with st.spinner("Summarizing..."):
                text = pasted or get_transcript(url)
                if len(text) > 16000:
                    st.info("Long video: only the first part is used.")
                    text = text[:16000]
                prompt = ("Summarize this video in English with the headings "
                          "Overview, Key Points (bullets) and Conclusion.\n\n" + text)
                st.session_state.summary = ask_groq([{"role": "user", "content": prompt}])
                st.session_state.transcript = text
                st.session_state.chat = []
        except Exception as e:
            st.error(f"Something went wrong: {e}")

if "summary" in st.session_state:
    st.markdown(st.session_state.summary)

    for msg in st.session_state.chat:
        st.chat_message(msg["role"]).write(msg["content"])

    question = st.chat_input("Ask about the video")
    if question:
        st.chat_message("user").write(question)
        system = {"role": "system", "content": "Answer using only this transcript:\n" + st.session_state.transcript}
        new = {"role": "user", "content": question}
        try:
            answer = ask_groq([system] + st.session_state.chat[-4:] + [new])
            st.chat_message("assistant").write(answer)
            st.session_state.chat += [new, {"role": "assistant", "content": answer}]
        except Exception as e:
            st.error(f"Something went wrong: {e}")
