# 🏮 CultureLens (文心透镜)

**An AI-Powered Companion for Understanding Chinese Classical Literature**

CultureLens helps international students bridge the cultural gap when reading Chinese classical texts by providing:
- 📚 **Cultural Decoding** - Understanding symbolism, historical context, and cross-cultural analogies
- 💭 **Subtext Analysis** - Revealing hidden meanings and emotional undertones
- 🕸️ **Relationship Mapping** - Visualizing character dynamics and social networks
- 📜 **Timeline Visualization** - Mapping historical events and dynasties
- 🎵 **Classical Poetry Analysis** - Analyzing 诗词 structure, rhyme, and imagery
- 🔊 **Audio Pronunciation** - Text-to-speech for Chinese passages
- 📝 **Collaborative Annotation** - Real-time shared annotations with WebSocket sync

---

## 🌟 Features

### 1. Cultural Decoder Agent
- Literal translations with cultural context
- Historical background and literary origins
- Cross-cultural analogies (e.g., "指鹿为马" → "Gaslighting")
- Modern usage examples
- HSK-level adapted explanations

### 2. Subtext Analyzer Agent
- Surface vs. implied meanings
- Emotional tone detection (sarcastic, affectionate, manipulative, etc.)
- Hidden intentions and motives
- Cultural reasons for indirect communication

### 3. Relationship Graph Generator
- Named Entity Recognition (NER) via BERT/RoBERTa Chinese model (with regex fallback)
- Relationship type classification (friend, enemy, lover, alliance, etc.)
- Sentiment analysis (positive, negative, neutral, complex)
- Interactive D3.js force-directed graph visualization

### 4. Timeline Generator
- Historical event extraction from classical texts
- Dynasty and era mapping
- Chronological visualization of narrative events

### 5. Classical Poetry Analyzer (诗词)
- Poem structure and form identification (律诗, 绝句, 词, etc.)
- Rhyme scheme and tonal pattern analysis
- Imagery and symbolism interpretation
- Historical and biographical context

### 6. Audio Pronunciation
- Text-to-speech for Chinese classical passages
- Multiple voice options via Edge TTS
- Inline playback in the UI

### 7. Collaborative Annotation
- Create shared annotation sessions
- Real-time sync via WebSocket
- Add, edit, and delete annotations collaboratively

### 8. Personalized Learning
- Adapts explanations to your HSK level (HSK1-HSK6)
- Warm, encouraging teaching persona
- RAG-enhanced with classical literature knowledge base

---

## 🏗️ Architecture

```
CultureLens/
├── backend/
│   ├── main.py                 # FastAPI application
│   ├── run_backend.py          # Backend server runner
│   ├── agents/
│   │   ├── cultural_decoder.py # Cultural explanation agent
│   │   ├── subtext_analyzer.py # Subtext analysis agent
│   │   ├── relationship_graph.py # Relationship extraction agent
│   │   ├── timeline_generator.py # Historical timeline agent
│   │   ├── poetry_analyzer.py  # Classical poetry analysis agent
│   │   └── persona_config.py   # Agent configuration
│   ├── annotations/
│   │   └── annotation_manager.py # Collaborative annotation manager
│   ├── rag/
│   │   ├── vector_store.py     # ChromaDB vector store
│   │   └── document_loader.py  # Literature corpus loader
│   ├── prompts/
│   │   ├── cultural_prompt.txt
│   │   ├── subtext_prompt.txt
│   │   └── relationship_prompt.txt
│   ├── schemas/
│   │   └── api_models.py       # Pydantic models
│   └── utils/
│       └── text_processing.py  # Text utilities
├── frontend/
│   ├── streamlit_app.py        # Streamlit UI
│   ├── annotation_page.py      # Collaborative annotation page
│   └── run_frontend.py         # Frontend runner
├── data/
│   ├── literature_corpus/      # Sample texts (红楼梦, 三国演义, etc.)
│   └── chroma_db/             # Vector database storage
├── requirements.txt
├── run_app.py                  # Full application launcher
└── README.md
```

---

## 🚀 Quick Start

### Prerequisites
- Python 3.10+
- An LLM API key (optional — mock mode works without one)

### 1. Clone & Install

```bash
cd CultureLens
pip install -r requirements.txt
```

Or use the interactive setup wizard:

```bash
python setup.py
```

This checks prerequisites, installs dependencies, creates your `.env` file, and optionally runs the test suite.

### 2. Configure Environment

Copy the example config and edit it:

```bash
cp .env.example .env
```

Then choose one of these options in your `.env`:

**Option 1: OpenAI**
```env
MODE=production
OPENAI_API_KEY=sk-your-openai-key-here
LLM_MODEL=gpt-4
```

**Option 2: DeepSeek**
```env
MODE=production
DEEPSEEK_API_KEY=your-deepseek-key-here
DEEPSEEK_API_BASE=https://api.deepseek.com/v1
LLM_MODEL=deepseek-chat
```

**Option 3: Any OpenAI-compatible API** (OpenRouter, local models, etc.)
```env
MODE=production
OPENAI_API_KEY=your-api-key
OPENAI_API_BASE=https://your-provider.com/v1
LLM_MODEL=your-model-name
```

**Option 4: Mock Mode** (no API key required)
```env
MODE=mock
```
Perfect for testing the UI and system flow without incurring API costs.

### 3. Start the Application

The easiest way — start everything at once:

```bash
python run_app.py
```

This launches the backend (port 8001) and frontend (port 8501) together.

Or start them separately:

**Terminal 1 — Backend:**
```bash
cd backend
python run_backend.py
```

**Terminal 2 — Frontend:**
```bash
cd frontend
python run_frontend.py
```

### 4. Open the UI

- **Frontend**: http://localhost:8501
- **API Docs**: http://localhost:8001/docs
- **Health Check**: http://localhost:8001/health

---

## 📖 Usage Examples

### Example 1: Analyzing an Idiom (指鹿为马)

**Input:**
```
Text: 指鹿为马
Context: 赵高欲为乱，恐群臣不听，乃先设验，持鹿献于二世，曰："马也。"
HSK Level: HSK4
```

**Output:**
- **Literal**: "point at deer, call it horse"
- **Cultural Meaning**: Deliberately distorting facts to test loyalty and manipulate reality
- **Historical Background**: From Records of the Grand Historian - Zhao Gao's power test
- **Western Analogy**: Similar to "gaslighting" or Orwell's 1984
- **Modern Usage**: Used to criticize political manipulation and doublespeak

### Example 2: Subtext in 红楼梦

**Input:**
```
Text: "妹妹今日气色不好，想必是昨夜没睡好吧。"
Speaker: 薛宝钗
Context: 宝钗看到黛玉和宝玉昨晚在一起聊到很晚
```

**Output:**
- **Surface Meaning**: "You don't look well today. You probably didn't sleep well."
- **Implied Meaning**: "I know you stayed up with Baoyu. I'm watching you."
- **Emotional Tone**: Passive-aggressive jealousy masked as concern
- **Hidden Intention**: Assert dominance, make Daiyu feel guilty
- **Why Indirect**: Direct accusation would damage Baochai's virtuous image

---

## 🔌 API Endpoints

### Analysis
- `POST /analyze/text` — Complete analysis (cultural + subtext + relationships + timeline)
- `POST /analyze/cultural` — Cultural decoding only
- `POST /analyze/subtext` — Subtext analysis only
- `POST /analyze/relationships` — Relationship graph only
- `POST /analyze/timeline` — Historical timeline generation
- `POST /analyze/poetry` — Classical poetry analysis (诗词)

### Audio
- `GET /audio/pronounce` — Chinese text-to-speech pronunciation
- `GET /audio/voices` — List available TTS voices

### Collaborative Annotation
- `POST /annotations/sessions` — Create annotation session
- `GET /annotations/sessions` — List all sessions
- `GET /annotations/sessions/{id}` — Get session annotations
- `POST /annotations/sessions/{id}/annotate` — Add annotation
- `PUT /annotations/sessions/{id}/{ann_id}` — Update annotation
- `DELETE /annotations/sessions/{id}/{ann_id}` — Delete annotation
- `WS /ws/annotations/{id}` — Real-time annotation sync

### Utility
- `GET /health` — Health check
- `GET /stats` — System statistics

### Example Request:
```bash
curl -X POST "http://localhost:8001/analyze/text" \
  -H "Content-Type: application/json" \
  -d '{
    "text": "指鹿为马",
    "context": "赵高欲为乱，恐群臣不听",
    "hsk_level": "HSK4"
  }'
```

---

## 🧠 Technical Highlights

### AI Architecture
- **Chain-of-Thought Reasoning**: Agents follow structured reasoning: Perception → Retrieval → Reasoning → Generation
- **RAG (Retrieval Augmented Generation)**: ChromaDB vector store with classical literature corpus
- **Few-Shot Prompting**: Domain-specific examples in prompt engineering
- **HSK-Adaptive Generation**: Dynamic difficulty adjustment

### Tech Stack
- **Backend**: FastAPI, Python 3.10+
- **AI/ML**: OpenAI SDK (compatible with OpenAI, DeepSeek, OpenRouter, and any OpenAI-compatible API)
- **Vector DB**: ChromaDB
- **Frontend**: Streamlit, D3.js
- **Audio**: Edge TTS (text-to-speech)
- **Real-time**: WebSocket (collaborative annotations)
- **NLP**: BERT/RoBERTa Chinese NER via Hugging Face Transformers (regex fallback)

---

## 🎯 HSK Level Adaptation

The system automatically adapts explanations to your proficiency level:

| HSK Level | Vocabulary Size | Sentence Complexity | Cultural Depth |
|-----------|----------------|---------------------|----------------|
| HSK1-2    | 500-1000 chars | Very simple         | Basic facts    |
| HSK3-4    | 1500-2500 chars| Moderate            | Cultural context|
| HSK5-6    | 3500+ chars    | Advanced            | Literary depth |

---

## 🛠️ Development

### Running Tests
```bash
python test_system.py
```

### Code Formatting
```bash
black backend/ frontend/
```

### Adding Literature Corpus

Add JSON files to `data/literature_corpus/`:

```json
{
  "title": "三国演义 - 桃园结义",
  "content": "飞庄后有一桃园...",
  "characters": "刘备,关羽,张飞",
  "source": "三国演义"
}
```

The vector store will automatically index new documents on startup.

---

## 🔮 Future Enhancements

- [x] Real-time collaborative annotation
- [x] Audio pronunciation guides
- [x] Timeline visualization for historical events
- [ ] Multi-user learning rooms
- [ ] Mobile app (React Native)
- [x] Advanced NER with BERT/RoBERTa Chinese models
- [x] Support for classical poetry (诗词)
- [ ] PDF/EPUB document upload

---

## 📝 License

MIT License - Feel free to use for educational purposes

---

## 🙏 Acknowledgments

- Classical Chinese literature corpus inspired by 红楼梦, 三国演义, 史记
- Built with OpenAI GPT-4 / DeepSeek / OpenRouter
- Audio powered by Microsoft Edge TTS
- UI inspired by traditional Chinese aesthetics

---

## 📧 Contact

For questions or collaboration:
- GitHub Issues: [Create an issue](https://github.com/ramzanalisonnet/CultureLens/issues)
- Email: ramzanalisonnet@gmail.com

---

**愿天下学子，皆能领悟中华文化之美。**  
*May all learners appreciate the beauty of Chinese culture.*

🏮 CultureLens - Bridging Cultures, One Character at a Time
