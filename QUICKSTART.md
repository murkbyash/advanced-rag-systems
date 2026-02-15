# 🚀 Quick Start Guide

Get up and running with the Advanced RAG System in 5 minutes!

## Prerequisites

- Python 3.10 or higher
- Mistral AI API key ([Get it free here](https://console.mistral.ai/))

## Step 1: Clone and Setup

```bash
# Clone the repository
git clone https://github.com/yourusername/advanced-rag-system.git
cd advanced-rag-system

# Run the setup script
chmod +x setup.sh
./setup.sh
```

## Step 2: Configure API Key

Edit the `.env` file and add your Mistral AI API key:

```bash
nano .env  # or use any text editor
```

Add your key:
```
MISTRAL_API_KEY=your_actual_api_key_here
```

## Step 3: Start the Application

### Option A: Run Locally

**Terminal 1 - Start API:**
```bash
source venv/bin/activate


```

You should see:
```
INFO:     Uvicorn running on http://0.0.0.0:8000
```

**Terminal 2 - Start Streamlit:**
```bash
source venv/bin/activate
streamlit run app.py
```

You should see:
```
You can now view your Streamlit app in your browser.
Local URL: http://localhost:8501
```

### Option B: Run with Docker

```bash
# Make sure .env has your API key
docker-compose up -d

# Check status
docker-compose ps
```

## Step 4: Upload Documents

1. Open your browser to http://localhost:8501
2. Go to the "📤 Upload Documents" tab
3. Click "Browse files" or drag & drop your documents
4. Supported formats: PDF, TXT, DOCX, CSV, MD
5. Click "🚀 Process Documents"

## Step 5: Ask Questions

1. Go to the "💬 Ask Questions" tab
2. Type your question in the input box
3. Click "🔍 Get Answer"
4. View the answer with sources and metrics

## Example Questions

Try these questions with your uploaded documents:

- "What is the main topic of this document?"
- "Summarize the key points"
- "What are the important dates mentioned?"
- "Who are the main people or organizations?"
- "What conclusions are drawn?"

## Verify Installation

Run the test script to verify everything works:

```bash
# Make sure API is running first
python test_api.py
```

You should see all tests passing ✅

## Common Issues

### Issue: "API is not running"
**Solution:** Make sure you started the API with `python api.py`

### Issue: "MISTRAL_API_KEY not set"
**Solution:** Edit `.env` and add your API key

### Issue: "Port already in use"
**Solution:** 
- For API (port 8000): `lsof -i :8000` then kill the process
- For Streamlit (port 8501): `lsof -i :8501` then kill the process

### Issue: "Module not found"
**Solution:** Activate virtual environment and reinstall:
```bash
source venv/bin/activate
pip install -r requirements.txt
```

## Next Steps

- 📖 Read the full [README.md](README.md) for detailed documentation
- 🔧 Customize settings in `.env`
- 🐳 Deploy with Docker for production
- 📊 Check system stats in the Streamlit sidebar
- 🧪 Run tests with `python test_api.py`

## Need Help?

- Check the [README.md](README.md) for comprehensive documentation
- Review [API Documentation](http://localhost:8000/docs) (when API is running)
- Create an issue on GitHub

---

**Happy querying! 🎉**
