# 🚀 CultureLens Quick Start Guide

Welcome to CultureLens! Follow these steps to get up and running in 5 minutes.

## Step 1: Install Dependencies

```bash
pip install -r requirements.txt
```

This will install all required packages including FastAPI, Streamlit, ChromaDB, and more.

## Step 2: Configure API Keys (Optional for Testing)

CultureLens can run in two modes:

### Option A: Mock Mode (No API Key Needed)
Perfect for testing the system without incurring API costs.

**Just skip this step!** The system will automatically use mock responses.

### Option B: Production Mode (With LLM API)
For production use with real AI-powered analysis.

1. Copy the example environment file:
```bash
cp .env.example .env
```

2. Edit `.env` and add your API key:

**For OpenAI:**
```env
OPENAI_API_KEY=sk-your-openai-key-here
LLM_MODEL=gpt-4
```

**For DeepSeek:**
```env
DEEPSEEK_API_KEY=your-deepseek-key-here
DEEPSEEK_API_BASE=https://api.deepseek.com/v1
LLM_MODEL=deepseek-chat
```

## Step 3: Start the Application

### Option A: Start Everything at Once (Recommended)

```bash
python run_app.py
```

This will:
- Start the backend API server on port 8001
- Start the Streamlit UI on port 8501
- Open your browser automatically

### Option B: Start Backend and Frontend Separately

**Terminal 1 - Backend:**
```bash
cd backend
python run_backend.py
```

**Terminal 2 - Frontend:**
```bash
cd frontend
python run_frontend.py
```

## Step 4: Use CultureLens!

Once both servers are running:

1. **Open your browser**: http://localhost:8501
2. **Try an example**: Click "指鹿为马" in the sidebar
3. **Click "Analyze All"**: See all three types of analysis

### Try These Examples:

**Example 1: Famous Idiom**
- Text: `指鹿为马`
- Context: `赵高欲为乱，恐群臣不听，乃先设验，持鹿献于二世，曰："马也。"`

**Example 2: Red Chamber Dream**
- Text: `黛玉冷笑道："我说呢，亏在那里绊住了。原来有'新人'了，比不得我这'老人'了。"`
- Context: `宝玉未来看黛玉，黛玉心中不悦`

**Example 3: Three Kingdoms**
- Text: `桃园三结义`
- Context: `刘备、关羽、张飞在桃园结为兄弟`

## API Access

The backend API is also available at: http://localhost:8001

- **API Documentation**: http://localhost:8001/docs
- **Health Check**: http://localhost:8001/health

### Example API Call:

```bash
curl -X POST "http://localhost:8001/analyze/text" \
  -H "Content-Type: application/json" \
  -d '{
    "text": "指鹿为马",
    "context": "赵高欲为乱",
    "hsk_level": "HSK4"
  }'
```

## Troubleshooting

### Backend won't start
- Check if port 8001 is already in use
- Make sure all dependencies are installed: `pip install -r requirements.txt`
- Check for Python version: Requires Python 3.10+

### Frontend can't connect to backend
- Ensure backend is running on http://localhost:8001
- Check the backend terminal for any error messages
- Try accessing http://localhost:8001/health in your browser

### "No API key found" warning
- This is normal if you want to test in mock mode
- To use real LLM, create a `.env` file with your API key (see Step 2)

### ChromaDB errors
- Delete the `data/chroma_db` folder and restart
- The system will recreate it automatically

## System Requirements

- **Python**: 3.10 or higher
- **RAM**: 4GB minimum (8GB recommended)
- **Disk**: 500MB free space
- **OS**: Windows, macOS, or Linux

## What's Next?

- 📚 Read the full [README.md](README.md) for detailed documentation
- 🔧 Explore the [API documentation](http://localhost:8001/docs)
- 💡 Add your own literature corpus in `data/literature_corpus/`
- 🎨 Customize the UI in `frontend/streamlit_app.py`

## Need Help?

- Check existing issues on GitHub
- Create a new issue with:
  - Your operating system
  - Python version (`python --version`)
  - Error messages (if any)

---

**Enjoy exploring Chinese classical literature with CultureLens! 🏮**

愿你在文学的世界中，找到心灵的共鸣。
