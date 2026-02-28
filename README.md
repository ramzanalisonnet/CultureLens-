# 🏮 CultureLens (文心透镜)

**An AI-Powered Companion for Understanding Chinese Classical Literature**

CultureLens helps international students bridge the cultural gap when reading Chinese classical texts by providing:
- 📚 **Cultural Decoding** - Understanding symbolism, historical context, and cross-cultural analogies
- 💭 **Subtext Analysis** - Revealing hidden meanings and emotional undertones
- 🕸️ **Relationship Mapping** - Visualizing character dynamics and social networks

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
- Named Entity Recognition (NER) for character extraction
- Relationship type classification (friend, enemy, lover, alliance, etc.)
- Sentiment analysis (positive, negative, neutral, complex)
- Interactive D3.js force-directed graph visualization

### 4. Personalized Learning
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
- OpenAI API key OR DeepSeek API key

### 1. Clone & Install

```bash
cd CultureLens
pip install -r requirements.txt
```

### 2. Configure API Keys

Create a `.env` file in the project root:

```env
# Option 1: OpenAI
OPENAI_API_KEY=sk-your-openai-key-here
LLM_MODEL=gpt-4

# Option 2: DeepSeek (OpenAI-compatible)
DEEPSEEK_API_KEY=your-deepseek-key-here
DEEPSEEK_API_BASE=https://api.deepseek.com/v1
LLM_MODEL=deepseek-chat

# Option 3: Run in Mock Mode (no API key required for testing)
# Just leave the keys blank - the system will use mock responses
```

### 3. Start Backend Server

```bash
cd backend
python run_backend.py
```

The API will be available at `http://localhost:8001`

### 4. Start Frontend UI

Open a new terminal:

```bash
cd frontend
python run_frontend.py
```

The UI will open in your browser at `http://localhost:8501`

Alternatively, start everything at once:

```bash
python run_app.py
```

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
- `POST /analyze/text` — Complete analysis (cultural + subtext + relationships)
- `POST /analyze/cultural` — Cultural decoding only
- `POST /analyze/subtext` — Subtext analysis only
- `POST /analyze/relationships` — Relationship graph only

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
- **AI/ML**: LangChain, OpenAI/DeepSeek API
- **Vector DB**: ChromaDB
- **Frontend**: Streamlit, D3.js
- **NLP**: Regex-based NER (upgradeable to transformer models)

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
- [ ] Timeline visualization for historical events
- [ ] Multi-user learning rooms
- [ ] Mobile app (React Native)
- [ ] Advanced NER with BERT/RoBERTa Chinese models
- [ ] Support for classical poetry (诗词)
- [ ] PDF/EPUB document upload

---

## 📝 License

MIT License - Feel free to use for educational purposes

---

## 🙏 Acknowledgments

- Classical Chinese literature corpus inspired by 红楼梦, 三国演义, 史记
- Built with OpenAI GPT-4 / DeepSeek-V3
- UI inspired by traditional Chinese aesthetics

---

## 📧 Contact

For questions or collaboration:
- GitHub Issues: [Create an issue](https://github.com/yourusername/CultureLens/issues)
- Email: your.email@example.com

---

**愿天下学子，皆能领悟中华文化之美。**  
*May all learners appreciate the beauty of Chinese culture.*

🏮 CultureLens - Bridging Cultures, One Character at a Time
