"""
Streamlit Frontend for Advanced RAG System
Interactive UI for document upload and Q&A
"""
import streamlit as st
import requests
import time
from pathlib import Path
import os

# Configure page
st.set_page_config(
    page_title="Advanced RAG System",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)

# API Configuration
API_BASE_URL = os.getenv("API_BASE_URL", "http://localhost:8000")

# Custom CSS

st.markdown("""
<style>

/* Force dark background for expander content */
[data-testid="stExpander"] > div {
    background-color: #0e1117 !important;
}

/* Remove light container inside expander */
[data-testid="stExpander"] div[role="region"] {
    background-color: #0e1117 !important;
}

/* Fix all text color inside expander */
[data-testid="stExpander"] * {
    color: #ffffff !important;
}

/* Fix captions specifically */
[data-testid="stExpander"] p,
[data-testid="stExpander"] span,
[data-testid="stExpander"] div {
    color: #ffffff !important;
}

</style>
""", unsafe_allow_html=True)


def check_api_health():
    """Check if API is running"""
    try:
        response = requests.get(f"{API_BASE_URL}/health", timeout=5)
        return response.status_code == 200
    except:
        return False


def upload_documents(files):
    """Upload documents to API"""
    files_data = [
        ("files", (file.name, file, file.type))
        for file in files
    ]

    response = requests.post(
        f"{API_BASE_URL}/upload",
        files=files_data
    )

    return response.json()


def query_rag(question, k=5, use_cache=True):
    """Query the RAG system"""
    payload = {
        "question": question,
        "k": k,
        "use_cache": use_cache
    }

    response = requests.post(
        f"{API_BASE_URL}/query",
        json=payload
    )

    return response.json()


def get_stats():
    """Get system statistics"""
    response = requests.get(f"{API_BASE_URL}/stats")
    return response.json()


def clear_data():
    """Clear all data"""
    response = requests.post(f"{API_BASE_URL}/clear")
    return response.json()


def main():
    """Main Streamlit application"""

    # Header
    st.markdown('<div class="main-header">🤖 Advanced RAG System</div>',
                unsafe_allow_html=True)
    st.markdown(
        '<div class="sub-header">Intelligent Document Q&A Platform with Hybrid Search</div>',
        unsafe_allow_html=True
    )

    # Check API health
    if not check_api_health():
        st.error("⚠️ API is not running! Please start the FastAPI server first.")
        st.code("python api.py", language="bash")
        st.stop()

    # Sidebar
    with st.sidebar:
        st.header("⚙️ Configuration")

        # Settings
        st.subheader("Search Settings")
        k_value = st.slider("Number of Results (K)", 1, 10, 5)
        use_cache = st.checkbox("Use Cache", value=True)

        st.divider()

        # System Stats
        st.subheader("📊 System Statistics")
        if st.button("Refresh Stats"):
            try:
                stats = get_stats()

                # Vector Store Stats
                st.metric(
                    "Documents Indexed",
                    stats["vector_store"]["num_documents"]
                )

                # Cache Stats
                st.metric(
                    "Cache Size",
                    stats["cache"]["total_keys"]
                )

                # Configuration
                with st.expander("Configuration Details"):
                    config = stats["configuration"]
                    st.write(f"**Chunk Size:** {config['chunk_size']}")
                    st.write(f"**Chunk Overlap:** {config['chunk_overlap']}")
                    st.write(f"**LLM Model:** {config['llm_model']}")
                    st.write(
                        f"**Embedding Model:** {config['embedding_model']}")
                    st.write(f"**Hybrid Search:** {config['hybrid_search']}")

            except Exception as e:
                st.error(f"Error fetching stats: {str(e)}")

        st.divider()

        # Clear Data
        st.subheader("🗑️ Data Management")
        if st.button("Clear All Data", type="secondary"):
            if st.session_state.get('confirm_clear'):
                try:
                    result = clear_data()
                    st.success("✅ All data cleared!")
                    st.session_state['confirm_clear'] = False
                except Exception as e:
                    st.error(f"Error: {str(e)}")
            else:
                st.session_state['confirm_clear'] = True
                st.warning("Click again to confirm")

    # Main content
    tab1, tab2 = st.tabs(["📤 Upload Documents", "💬 Ask Questions"])

    # Tab 1: Upload Documents
    with tab1:
        st.header("Upload Your Documents")
        st.write("Supported formats: PDF, TXT, DOCX, CSV, MD")

        # Display results from the previous run if they exist
        if st.session_state.get('upload_result'):
            result = st.session_state.upload_result
            if result.get("success"):
                st.success("✅ Documents processed successfully!")
                col1, col2, col3 = st.columns(3)
                with col1:
                    st.metric("Documents", result.get("num_documents", "N/A"))
                with col2:
                    st.metric("Chunks Created", result.get(
                        "num_chunks", "N/A"))
                with col3:
                    st.metric("Time", f"{result.get('processing_time', 0.0)}s")
                with st.expander("Files Processed"):
                    for file in result.get("files_processed", []):
                        st.write(f"✓ {Path(file).name}")
            else:
                st.warning(
                    f"API Error: {result.get('detail', 'Unknown error')}")

            # Clear the result so it doesn't show on subsequent reruns
            del st.session_state.upload_result

        uploaded_files = st.file_uploader(
            "Choose files",
            type=['pdf', 'txt', 'docx', 'csv', 'md'],
            accept_multiple_files=True,
            help="Maximum 10 files, 50MB each"
        )

        if uploaded_files:
            st.write(f"**{len(uploaded_files)} file(s) selected:**")
            for file in uploaded_files:
                st.write(f"- {file.name} ({file.size / 1024:.2f} KB)")

            # Use session state to prevent double submission
            if 'processing_upload' not in st.session_state:
                st.session_state.processing_upload = False

            if st.button("🚀 Process Documents", type="primary", disabled=st.session_state.processing_upload):
                st.session_state.processing_upload = True
                with st.spinner("Processing documents... This may take a moment."):
                    try:
                        # Store result in session state to display after rerun
                        st.session_state.upload_result = upload_documents(
                            uploaded_files)
                    except Exception as e:
                        st.error(f"❌ An exception occurred: {str(e)}")
                        # Also store exception in session state to display it
                        st.session_state.upload_result = {
                            "success": False, "detail": str(e)}
                    finally:
                        # Reset state and rerun to re-enable button and display results
                        st.session_state.processing_upload = False
                        st.rerun()

    # Tab 2: Ask Questions
    with tab2:
        st.header("Ask Questions About Your Documents")

        # Question input
        question = st.text_input(
            "Enter your question:",
            placeholder="What is this document about?",
            help="Ask any question about your uploaded documents"
        )

        col1, col2 = st.columns([3, 1])
        with col1:
            ask_button = st.button(
                "🔍 Get Answer", type="primary", disabled=not question)
        with col2:
            clear_chat = st.button("🗑️ Clear Chat")

        if clear_chat:
            if 'chat_history' in st.session_state:
                st.session_state['chat_history'] = []

        # Initialize chat history
        if 'chat_history' not in st.session_state:
            st.session_state['chat_history'] = []

        # Process question
        if ask_button and question:
            with st.spinner("Searching and generating answer..."):
                try:
                    start_time = time.time()
                    result = query_rag(question, k=k_value,
                                       use_cache=use_cache)

                    # Add to chat history
                    st.session_state['chat_history'].insert(0, {
                        'question': question,
                        'result': result
                    })

                except Exception as e:
                    st.error(f"❌ Error: {str(e)}")

        # Display chat history
        if st.session_state['chat_history']:
            st.divider()

            for i, chat in enumerate(st.session_state['chat_history']):
                with st.container():
                    # Question
                    st.markdown(
                        f"**Question {len(st.session_state['chat_history']) - i}:**")
                    st.info(chat['question'])

                    # Answer
                    result = chat['result']
                    st.markdown("**Answer:**")
                    st.success(result['answer'])

                    # Metrics
                    col1, col2, col3, col4 = st.columns(4)
                    with col1:
                        cache_icon = "💾" if result.get('from_cache') else "🔄"
                        st.metric("Cache", cache_icon)
                    with col2:
                        st.metric("Query Time", f"{result['query_time']}s")
                    with col3:
                        st.metric("Sources", result['num_sources'])
                    with col4:
                        if result.get('search_method'):
                            st.metric(
                                "Search", result['search_method'].title())

                    # Sources
                    label = "📚 View " + str(result['num_sources']) + " Sources"
                    with st.expander(label):
                        for j, source in enumerate(result["sources"], 1):
                            st.markdown(f"### Source {j}")
                            st.caption(f"{source['source']}")
                            if source.get("page"):
                                st.caption(f"Page {source['page']}")
                            st.caption(
                                f"Relevance: {source['relevance_score']:.3f}")
                            st.write(source["preview"])
                            st.divider()

        else:
            st.info("👆 Upload documents and ask questions to get started!")


if __name__ == "__main__":
    main()
