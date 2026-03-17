"""
Document Loader for CultureLens RAG System
Loads and processes Chinese classical literature documents
"""

from typing import List, Dict, Optional
from pathlib import Path
import json


class Document:
    """Simple document class"""
    def __init__(self, content: str, metadata: Dict[str, str]):
        self.page_content = content
        self.metadata = metadata


class LiteratureDocumentLoader:
    """
    Loads Chinese classical literature documents and prepares them for RAG
    """
    
    def __init__(self, corpus_path: str = None):
        """
        Initialize document loader
        
        Args:
            corpus_path: Path to literature corpus directory
        """
        if corpus_path is None:
            # Default to data/literature_corpus relative to project root
            current_file = Path(__file__).resolve()
            project_root = current_file.parent.parent.parent
            corpus_path = project_root / "data" / "literature_corpus"
        
        self.corpus_path = Path(corpus_path)
        self.documents = []
    
    def load_documents(self) -> List[Document]:
        """
        Load all documents from corpus directory
        
        Returns:
            List of Document objects
        """
        documents = []
        
        if not self.corpus_path.exists():
            print(f"Warning: Corpus path {self.corpus_path} does not exist")
            return documents
        
        # Load all .txt and .json files
        for file_path in self.corpus_path.glob("**/*"):
            if file_path.suffix in [".txt", ".json"]:
                try:
                    if file_path.suffix == ".json":
                        docs = self._load_json_file(file_path)
                    else:
                        docs = self._load_text_file(file_path)
                    documents.extend(docs)
                except Exception as e:
                    print(f"Error loading {file_path}: {e}")
        
        self.documents = documents
        return documents
    
    def _load_text_file(self, file_path: Path) -> List[Document]:
        """Load plain text file and chunk it"""
        with open(file_path, "r", encoding="utf-8") as f:
            content = f.read()
        
        # Split into chunks (by paragraph or fixed size)
        chunks = self._chunk_text(content)
        
        documents = []
        for i, chunk in enumerate(chunks):
            doc = Document(
                content=chunk,
                metadata={
                    "source": str(file_path.name),
                    "chunk_id": str(i),
                    "type": "text"
                }
            )
            documents.append(doc)
        
        return documents
    
    def _load_json_file(self, file_path: Path) -> List[Document]:
        """Load structured JSON file"""
        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        
        documents = []
        
        # Handle different JSON structures
        if isinstance(data, list):
            for i, item in enumerate(data):
                if not isinstance(item, dict):
                    continue
                doc = self._create_doc_from_dict(item, file_path, i)
                if doc:
                    documents.append(doc)
        elif isinstance(data, dict):
            doc = self._create_doc_from_dict(data, file_path, 0)
            if doc:
                documents.append(doc)
        
        return documents
    
    def _create_doc_from_dict(self, data: Dict, file_path: Path, idx: int) -> Optional[Document]:
        """Create document from dictionary"""
        # Extract content field (flexible key names)
        content = data.get("content") or data.get("text") or data.get("passage") or ""
        
        if not content:
            return None
        
        # Extract metadata
        metadata = {
            "source": str(file_path.name),
            "chunk_id": str(idx),
            "type": "json"
        }
        
        # Add additional metadata fields
        for key in ["title", "author", "dynasty", "chapter", "character", "idiom", "historical_period", "themes"]:
            if key in data:
                metadata[key] = str(data[key])
        
        return Document(content=content, metadata=metadata)
    
    def _chunk_text(self, text: str, chunk_size: int = 500, overlap: int = 50) -> List[str]:
        """
        Chunk text into smaller pieces with overlap
        
        Args:
            text: Full text to chunk
            chunk_size: Target size of each chunk (in characters)
            overlap: Overlap between chunks
        
        Returns:
            List of text chunks
        """
        # Simple chunking by character count
        # In production, use more sophisticated methods (semantic chunking, sentence boundaries)
        
        if len(text) <= chunk_size:
            return [text]
        
        chunks = []
        start = 0
        
        while start < len(text):
            end = start + chunk_size
            
            # Try to break at sentence boundary (。！？)
            if end < len(text):
                for punct in ["。", "！", "？", "\n\n", "\n"]:
                    punct_pos = text.rfind(punct, start, end)
                    if punct_pos != -1:
                        end = punct_pos + len(punct)
                        break
            
            chunk = text[start:end].strip()
            if chunk:
                chunks.append(chunk)
            
            # Guarantee forward progress to prevent infinite loop
            start = max(end - overlap, start + 1)
        
        return chunks
    
    def load_mock_data(self) -> List[Document]:
        """
        Create mock documents when corpus files don't exist
        Useful for testing and demo
        """
        mock_documents = [
            # 红楼梦 (Dream of the Red Chamber)
            Document(
                content="贾宝玉与林黛玉青梅竹马，两小无猜。黛玉寄居贾府，与宝玉朝夕相处，心意相通。薛宝钗亦住在贾府，端庄贤淑，深得王夫人喜爱。",
                metadata={"source": "红楼梦", "chapter": "第三回", "type": "narrative", "characters": "贾宝玉,林黛玉,薛宝钗"}
            ),
            Document(
                content="黛玉生性敏感多疑，常因小事与宝玉生气。宝玉对黛玉体贴入微，却不善言辞表达。宝钗善于察言观色，在长辈面前表现得体，众人都说她是贤妻良母的典范。",
                metadata={"source": "红楼梦", "chapter": "第八回", "type": "character_analysis"}
            ),
            
            # 三国演义 (Romance of the Three Kingdoms)
            Document(
                content="桃园三结义：东汉末年，刘备、关羽、张飞三人在张飞家的桃园义结金兰，立誓'不求同年同月同日生，但求同年同月同日死'。三人结为异姓兄弟，患难与共。",
                metadata={"source": "三国演义", "chapter": "第一回", "type": "historical_event", "characters": "刘备,关羽,张飞"}
            ),
            Document(
                content="指鹿为马：秦朝赵高专权，为试探群臣忠诚，献鹿于秦二世，称之为马。二世笑称：'丞相误矣，以鹿为马。'群臣或默，或顺赵高，或据实说鹿。赵高暗记说鹿者，后皆除之。此典故比喻颠倒黑白，混淆是非。",
                metadata={"source": "史记", "type": "idiom_origin", "idiom": "指鹿为马", "historical_period": "秦朝"}
            ),
            
            # Cultural concepts
            Document(
                content="面子文化：中国传统社会高度重视'面子'，即个人的社会形象和尊严。给人面子意味着尊重对方，让对方在公众场合保持尊严。伤人面子则是严重的冒犯。在沟通中，中国人常用委婉、间接的方式表达，以避免让对方失去面子。",
                metadata={"source": "文化概念", "type": "cultural_concept", "concept": "面子"}
            ),
            Document(
                content="含蓄沟通：中国文化推崇含蓄表达，认为直截了当过于鲁莽。高明的沟通是'话中有话'，让对方领会言外之意。这种沟通方式强调语境理解和人际敏感度。",
                metadata={"source": "文化概念", "type": "cultural_concept", "concept": "含蓄"}
            ),
            
            # More idioms
            Document(
                content="金盆洗手：武侠小说中常见的仪式，指江湖人士宣布退出武林，不再参与江湖恩怨。仪式上会用金盆盛水洗手，象征洗净过去的血腥和恩怨。现比喻从危险或不正当的行业中脱身。",
                metadata={"source": "武侠文化", "type": "idiom_origin", "idiom": "金盆洗手"}
            ),
            Document(
                content="青梅竹马：出自李白《长干行》：'郎骑竹马来，绕床弄青梅。同居长干里，两小无嫌猜。'形容男女儿童天真无邪地在一起玩耍的情景，后指从小一起长大的伴侣或朋友。",
                metadata={"source": "唐诗", "type": "idiom_origin", "idiom": "青梅竹马", "author": "李白"}
            ),
        ]
        
        return mock_documents


def load_literature_corpus() -> List[Document]:
    """
    Convenience function to load literature corpus
    
    Returns:
        List of documents
    """
    loader = LiteratureDocumentLoader()
    documents = loader.load_documents()
    
    # If no documents found, load mock data
    if not documents:
        print("No corpus files found, loading mock data...")
        documents = loader.load_mock_data()
    
    return documents
