"""
Timeline Generator Agent for CultureLens
Extracts historical events and generates interactive timeline visualizations
"""

import json
from typing import Optional, Dict
import os

from schemas.api_models import TimelineEvent, TimelineResponse, HSKLevel
from rag.vector_store import get_vector_store
from agents.persona_config import get_agent_config, get_hsk_instruction


class TimelineGeneratorAgent:
    """
    Agent that generates historical timelines for Chinese classical texts.

    Steps:
    1. Identify the text's historical period and key events
    2. Retrieve relevant background from RAG
    3. Build an ordered list of events with dates and descriptions
    4. Return structured data for D3.js timeline rendering
    """

    def __init__(self, llm_client=None):
        self.llm_client = llm_client
        self.vector_store = get_vector_store()
        self.config = get_agent_config("timeline_generator")

    # ── Public API ────────────────────────────────────────────────────────

    def generate_timeline(
        self,
        text: str,
        context: Optional[str] = None,
        hsk_level: HSKLevel = HSKLevel.HSK3,
    ) -> TimelineResponse:
        """Generate a historical timeline for the given Chinese text."""
        if not context:
            context = text

        rag_results = self._retrieve_historical_context(text)
        rag_context = self._format_rag_results(rag_results)

        if self.llm_client:
            timeline_data = self._generate_with_llm(text, context, rag_context, hsk_level)
        else:
            timeline_data = self._generate_mock_timeline(text, hsk_level)

        return self._build_response(timeline_data)

    # ── RAG retrieval ─────────────────────────────────────────────────────

    def _retrieve_historical_context(self, text: str, n_results: int = 3) -> list:
        try:
            return self.vector_store.search(
                f"{text} 历史 朝代 事件", n_results=n_results
            )
        except Exception as e:
            print(f"Timeline RAG retrieval error: {e}")
            return []

    def _format_rag_results(self, results: list) -> str:
        if not results:
            return "No additional historical context available."
        formatted = "=== HISTORICAL BACKGROUND ===\n"
        for i, r in enumerate(results, 1):
            content = r.get("content", "")
            source = r.get("metadata", {}).get("source", "Unknown")
            formatted += f"\n[Source {i}: {source}]\n{content}\n"
        return formatted

    # ── LLM generation ────────────────────────────────────────────────────

    def _generate_with_llm(
        self, text: str, context: str, rag_context: str, hsk_level: HSKLevel
    ) -> Dict:
        hsk_instruction = get_hsk_instruction(hsk_level.value)
        prompt = self._build_prompt(text, context, rag_context, hsk_instruction)

        try:
            response = self.llm_client.chat.completions.create(
                model=os.getenv("LLM_MODEL", "gpt-4"),
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "You are an expert Chinese history teacher. "
                            "Given a Chinese text, produce a JSON timeline of related historical events. "
                            "ALL text MUST be in ENGLISH. You may include Chinese terms in parentheses."
                        ),
                    },
                    {"role": "user", "content": prompt},
                ],
                temperature=self.config["temperature"],
                max_tokens=self.config["max_tokens"],
                timeout=90,
            )
            raw = response.choices[0].message.content
            return self._parse_llm_response(raw, text, hsk_level)
        except Exception as e:
            print(f"Timeline LLM error: {e}")
            return self._generate_mock_timeline(text, hsk_level)

    def _build_prompt(
        self, text: str, context: str, rag_context: str, hsk_instruction: str
    ) -> str:
        return f"""Analyze the following Chinese text and generate a timeline of related historical events.

Text: {text}
Context: {context}

{rag_context}

{hsk_instruction}

Return a JSON object with this exact structure:
{{
  "title": "Timeline title in English",
  "dynasty": "Dynasty or period name",
  "time_span": "e.g. 230-206 BCE",
  "events": [
    {{
      "year": "210 BCE",
      "year_numeric": -210,
      "title": "Short title",
      "description": "2-3 sentence description in English",
      "category": "origin|context|consequence|related",
      "significance": "high|medium|low",
      "source": "Literary or historical source"
    }}
  ]
}}

Include 4-8 events ordered chronologically. Categories:
- "origin": The event that directly gave rise to the idiom/passage
- "context": Events that set the stage
- "consequence": What happened as a result
- "related": Related historical events that help understanding

ALL descriptions MUST be in English."""

    def _parse_llm_response(self, raw: str, text: str, hsk_level: HSKLevel) -> Dict:
        if not raw or not raw.strip():
            return self._generate_mock_timeline(text, hsk_level)
        try:
            json_start = raw.find("{")
            json_end = raw.rfind("}") + 1
            if json_start != -1 and json_end > json_start:
                parsed = json.loads(raw[json_start:json_end])
                if isinstance(parsed, dict) and parsed.get("events"):
                    return parsed
        except (json.JSONDecodeError, ValueError) as e:
            print(f"Timeline JSON parsing error: {e}")
        return self._generate_mock_timeline(text, hsk_level)

    # ── Mock data ─────────────────────────────────────────────────────────

    def _generate_mock_timeline(self, text: str, hsk_level: HSKLevel) -> Dict:
        """Generate rich mock timelines for common examples."""

        if "指鹿为马" in text or "赵高" in text:
            return {
                "title": "The Fall of Qin: Zhao Gao's Power Grab",
                "dynasty": "Qin Dynasty (秦朝)",
                "time_span": "230–206 BCE",
                "events": [
                    {
                        "year": "230–221 BCE",
                        "year_numeric": -225,
                        "title": "Qin Unifies China",
                        "description": "King Ying Zheng of Qin conquers all six rival states one by one, ending the Warring States period and founding China's first unified empire. He declares himself Qin Shi Huang — the First Emperor.",
                        "category": "context",
                        "significance": "high",
                        "source": "Records of the Grand Historian (史记)",
                    },
                    {
                        "year": "221 BCE",
                        "year_numeric": -221,
                        "title": "Qin Dynasty Established",
                        "description": "Qin Shi Huang standardizes writing, weights, measures, and currency across the empire. He also begins massive construction projects including the Great Wall and his mausoleum with the Terracotta Army.",
                        "category": "context",
                        "significance": "high",
                        "source": "Records of the Grand Historian (史记)",
                    },
                    {
                        "year": "210 BCE",
                        "year_numeric": -210,
                        "title": "Death of Qin Shi Huang",
                        "description": "The First Emperor dies during an inspection tour. His chief eunuch Zhao Gao and Prime Minister Li Si conspire to suppress the true will, which named the elder son Fusu as heir.",
                        "category": "context",
                        "significance": "high",
                        "source": "Records of the Grand Historian (史记)",
                    },
                    {
                        "year": "210 BCE",
                        "year_numeric": -210,
                        "title": "Zhao Gao's Conspiracy",
                        "description": "Zhao Gao forges an imperial edict ordering Prince Fusu to commit suicide, and installs the younger, more easily controlled Huhai as Qin Er Shi (Second Emperor). This marks the beginning of Zhao Gao's total control over the empire.",
                        "category": "context",
                        "significance": "high",
                        "source": "Records of the Grand Historian (史记)",
                    },
                    {
                        "year": "208 BCE",
                        "year_numeric": -208,
                        "title": "'Pointing at a Deer, Calling It a Horse'",
                        "description": "Zhao Gao presents a deer to the emperor and calls it a horse. Courtiers who agree it is a horse are kept; those who truthfully call it a deer are marked for elimination. This becomes the iconic test of political loyalty vs. truth — the origin of the idiom 指鹿为马.",
                        "category": "origin",
                        "significance": "high",
                        "source": "Records of the Grand Historian (史记)",
                    },
                    {
                        "year": "207 BCE",
                        "year_numeric": -207,
                        "title": "Zhao Gao Kills the Second Emperor",
                        "description": "Having consolidated total power, Zhao Gao forces Qin Er Shi to commit suicide. He briefly installs Fusu's son Ziying as king (no longer 'emperor'), but Ziying kills Zhao Gao within days.",
                        "category": "consequence",
                        "significance": "high",
                        "source": "Records of the Grand Historian (史记)",
                    },
                    {
                        "year": "206 BCE",
                        "year_numeric": -206,
                        "title": "Fall of the Qin Dynasty",
                        "description": "Rebel armies led by Liu Bang and Xiang Yu overthrow the Qin. Ziying surrenders to Liu Bang, ending the dynasty after only 15 years. The idiom 指鹿为马 comes to symbolize how authoritarian manipulation leads to the destruction of empires.",
                        "category": "consequence",
                        "significance": "high",
                        "source": "Records of the Grand Historian (史记)",
                    },
                ],
            }

        if "桃园" in text or "刘备" in text or "关羽" in text or "张飞" in text or "不求同年" in text:
            return {
                "title": "The Peach Garden Oath and the Three Kingdoms",
                "dynasty": "Late Eastern Han / Three Kingdoms (三国)",
                "time_span": "184–280 CE",
                "events": [
                    {
                        "year": "184 CE",
                        "year_numeric": 184,
                        "title": "Yellow Turban Rebellion",
                        "description": "A massive peasant uprising led by Zhang Jiao shakes the Eastern Han dynasty to its foundations. The imperial court calls on local warlords and volunteers to suppress the rebels — this is the backdrop against which Liu Bei, Guan Yu, and Zhang Fei first meet.",
                        "category": "context",
                        "significance": "high",
                        "source": "Romance of the Three Kingdoms (三国演义)",
                    },
                    {
                        "year": "184 CE",
                        "year_numeric": 184,
                        "title": "The Peach Garden Oath",
                        "description": "Liu Bei, Guan Yu, and Zhang Fei swear an oath of brotherhood in Zhang Fei's peach garden: 'We do not seek to be born on the same day, but we wish to die on the same day.' This oath becomes a symbol of loyalty and brotherhood in Chinese culture.",
                        "category": "origin",
                        "significance": "high",
                        "source": "Romance of the Three Kingdoms Ch.1 (三国演义)",
                    },
                    {
                        "year": "208 CE",
                        "year_numeric": 208,
                        "title": "Battle of Red Cliffs",
                        "description": "The allied forces of Liu Bei and Sun Quan defeat Cao Cao's much larger army using fire attacks. This decisive battle prevents Cao Cao from unifying China and sets the stage for the three-way split of power.",
                        "category": "related",
                        "significance": "high",
                        "source": "Romance of the Three Kingdoms (三国演义)",
                    },
                    {
                        "year": "219 CE",
                        "year_numeric": 219,
                        "title": "Death of Guan Yu",
                        "description": "Guan Yu is captured and executed by Sun Quan's forces after losing the strategic city of Jingzhou. His death devastates Liu Bei and Zhang Fei, triggering a chain of events driven by the brotherhood oath's promise of shared fate.",
                        "category": "consequence",
                        "significance": "high",
                        "source": "Romance of the Three Kingdoms (三国演义)",
                    },
                    {
                        "year": "221 CE",
                        "year_numeric": 221,
                        "title": "Zhang Fei Assassinated",
                        "description": "Driven to rage by Guan Yu's death, Zhang Fei is murdered by his own officers who fear his wrath. Two of the three sworn brothers are now dead, leaving Liu Bei alone.",
                        "category": "consequence",
                        "significance": "medium",
                        "source": "Romance of the Three Kingdoms (三国演义)",
                    },
                    {
                        "year": "223 CE",
                        "year_numeric": 223,
                        "title": "Death of Liu Bei",
                        "description": "After a catastrophic military campaign to avenge Guan Yu, Liu Bei falls ill and dies in Baidicheng. On his deathbed he entrusts his kingdom to Zhuge Liang. All three sworn brothers are gone — their bond of loyalty endures as one of China's most celebrated ideals.",
                        "category": "consequence",
                        "significance": "high",
                        "source": "Romance of the Three Kingdoms (三国演义)",
                    },
                ],
            }

        if "黛玉" in text or "宝玉" in text or "红楼" in text or "宝钗" in text:
            return {
                "title": "Dream of the Red Chamber — Key Events",
                "dynasty": "Qing Dynasty (清朝)",
                "time_span": "Story timeline within the Jia family",
                "events": [
                    {
                        "year": "Early Period",
                        "year_numeric": 1,
                        "title": "Jia Baoyu Born with a Jade",
                        "description": "Jia Baoyu is born with a mystical jade stone in his mouth — the 'Precious Jade' (通灵宝玉). This supernatural origin marks him as extraordinary and symbolizes both privilege and destiny.",
                        "category": "context",
                        "significance": "high",
                        "source": "Dream of the Red Chamber Ch.1-2 (红楼梦)",
                    },
                    {
                        "year": "Childhood",
                        "year_numeric": 2,
                        "title": "Lin Daiyu Enters the Jia Household",
                        "description": "After her mother's death, the fragile and brilliant Lin Daiyu is sent to live with her grandmother at the Jia estate. Her first meeting with Baoyu is electric — he feels they have met before, foreshadowing their deep spiritual connection.",
                        "category": "origin",
                        "significance": "high",
                        "source": "Dream of the Red Chamber Ch.3 (红楼梦)",
                    },
                    {
                        "year": "Youth",
                        "year_numeric": 3,
                        "title": "Xue Baochai Arrives",
                        "description": "Xue Baochai, practical and socially accomplished, arrives at the Jia estate. Her golden locket is said to be the destined match for Baoyu's jade. This creates the central love triangle that drives the novel.",
                        "category": "context",
                        "significance": "high",
                        "source": "Dream of the Red Chamber Ch.4-8 (红楼梦)",
                    },
                    {
                        "year": "Adolescence",
                        "year_numeric": 4,
                        "title": "Poetry Society and Garden Life",
                        "description": "The cousins form a poetry society in the Grand View Garden (大观园). This is the golden era — young, talented, and sheltered. Baoyu and Daiyu's love deepens through shared literary pursuits and emotional vulnerability.",
                        "category": "related",
                        "significance": "medium",
                        "source": "Dream of the Red Chamber Ch.37-38 (红楼梦)",
                    },
                    {
                        "year": "Crisis",
                        "year_numeric": 5,
                        "title": "Baoyu Marries Baochai (The Deception)",
                        "description": "The Jia family secretly arranges Baoyu's marriage to Baochai while telling him he is marrying Daiyu. When Baoyu lifts the bridal veil and discovers the switch, he collapses. This betrayal is the novel's emotional climax.",
                        "category": "consequence",
                        "significance": "high",
                        "source": "Dream of the Red Chamber Ch.96-97 (红楼梦)",
                    },
                    {
                        "year": "Tragedy",
                        "year_numeric": 6,
                        "title": "Lin Daiyu's Death",
                        "description": "Learning of Baoyu's marriage to Baochai, Daiyu burns her poetry manuscripts and dies of heartbreak. Her death at the same moment as Baoyu's wedding is one of the most mourned scenes in all Chinese literature.",
                        "category": "consequence",
                        "significance": "high",
                        "source": "Dream of the Red Chamber Ch.98 (红楼梦)",
                    },
                    {
                        "year": "Ending",
                        "year_numeric": 7,
                        "title": "Baoyu Renounces the World",
                        "description": "Disillusioned by love, loss, and the family's decline, Baoyu passes the imperial examination and then vanishes into the snow with a Buddhist monk — returning the jade to where it came from. The dream of the red chamber ends.",
                        "category": "consequence",
                        "significance": "high",
                        "source": "Dream of the Red Chamber Ch.120 (红楼梦)",
                    },
                ],
            }

        if "金盆洗手" in text:
            return {
                "title": "Golden Basin — Retirement from the Jianghu",
                "dynasty": "Wuxia Culture (武侠文化)",
                "time_span": "Ancient to modern",
                "events": [
                    {
                        "year": "Ancient",
                        "year_numeric": -500,
                        "title": "Rise of the Jianghu",
                        "description": "The 'Jianghu' (江湖, literally 'rivers and lakes') emerges as a parallel world of wandering warriors, martial artists, and outlaws who live outside the law. It has its own codes of honor, loyalty, and justice.",
                        "category": "context",
                        "significance": "medium",
                        "source": "Chinese martial arts tradition",
                    },
                    {
                        "year": "Song Dynasty",
                        "year_numeric": 1000,
                        "title": "Water Margin Heroes",
                        "description": "The 108 outlaws of Liangshan Marsh in the classic novel 'Water Margin' (水浒传) exemplify Jianghu life — brotherhood, rebellion, and the tension between loyalty and law. Several heroes ultimately seek to retire from violence.",
                        "category": "related",
                        "significance": "medium",
                        "source": "Water Margin (水浒传)",
                    },
                    {
                        "year": "Ming-Qing Era",
                        "year_numeric": 1500,
                        "title": "The Golden Basin Ceremony Established",
                        "description": "The 'Golden Basin Washing Hands' (金盆洗手) ceremony becomes a recognized Jianghu ritual. A martial artist publicly washes their hands in a golden basin to symbolize leaving behind all debts, feuds, and violence forever.",
                        "category": "origin",
                        "significance": "high",
                        "source": "Wuxia literary tradition",
                    },
                    {
                        "year": "20th Century",
                        "year_numeric": 1960,
                        "title": "Jin Yong Popularizes the Concept",
                        "description": "Novelist Jin Yong (金庸) immortalizes the concept in his legendary wuxia novels. Characters like Linghu Chong and others face the dramatic tension: can one truly leave the Jianghu, or does the Jianghu never let you go?",
                        "category": "related",
                        "significance": "high",
                        "source": "Jin Yong novels (金庸武侠小说)",
                    },
                    {
                        "year": "Modern",
                        "year_numeric": 2020,
                        "title": "Modern Idiomatic Usage",
                        "description": "Today '金盆洗手' is used broadly to mean quitting a risky profession or lifestyle. A stock trader leaving the market, a gambler quitting, or anyone leaving a volatile field might say: '我要金盆洗手了!' — half-serious, half-humorous.",
                        "category": "consequence",
                        "significance": "medium",
                        "source": "Modern Chinese usage",
                    },
                ],
            }

        # ── Generic fallback timeline ──
        return {
            "title": f"Historical Context for '{text[:20]}...'",
            "dynasty": "Chinese Classical Period",
            "time_span": "Ancient to modern",
            "events": [
                {
                    "year": "Ancient China",
                    "year_numeric": -1000,
                    "title": "Origins in Classical Literature",
                    "description": f"The concept expressed in '{text[:30]}' has roots in classical Chinese philosophy and literature. Many Chinese idioms and expressions trace back to foundational texts like the Analects of Confucius, the Tao Te Ching, and the Records of the Grand Historian.",
                    "category": "context",
                    "significance": "medium",
                    "source": "Classical Chinese literature",
                },
                {
                    "year": "Imperial Era",
                    "year_numeric": 200,
                    "title": "Literary Codification",
                    "description": "During the Han through Tang dynasties, many common expressions became standardized as literary allusions (典故). Scholars would study these references as part of civil service exam preparation, embedding them deeply into educated Chinese culture.",
                    "category": "related",
                    "significance": "medium",
                    "source": "Chinese literary tradition",
                },
                {
                    "year": "Ming-Qing Period",
                    "year_numeric": 1500,
                    "title": "Classical Novels Spread Cultural Knowledge",
                    "description": "The great novels of the Ming and Qing dynasties — Dream of the Red Chamber, Romance of the Three Kingdoms, Water Margin, and Journey to the West — brought classical allusions and historical references to a much wider audience through storytelling.",
                    "category": "related",
                    "significance": "medium",
                    "source": "Four Great Classical Novels (四大名著)",
                },
                {
                    "year": "Modern Era",
                    "year_numeric": 2000,
                    "title": "Contemporary Usage",
                    "description": "Classical Chinese expressions continue to thrive in modern Mandarin. They appear in news headlines, political speeches, social media, and daily conversation — connecting contemporary speakers to thousands of years of cultural heritage.",
                    "category": "consequence",
                    "significance": "medium",
                    "source": "Modern Chinese usage",
                },
            ],
        }

    # ── Build response ────────────────────────────────────────────────────

    def _build_response(self, data: Dict) -> TimelineResponse:
        events = []
        for ev in data.get("events", []):
            try:
                events.append(
                    TimelineEvent(
                        year=ev.get("year", "Unknown"),
                        year_numeric=int(ev.get("year_numeric", 0)),
                        title=ev.get("title", ""),
                        description=ev.get("description", ""),
                        category=ev.get("category", "related"),
                        significance=ev.get("significance", "medium"),
                        source=ev.get("source"),
                    )
                )
            except Exception as e:
                print(f"Error parsing timeline event: {e}")

        # Sort by year_numeric
        events.sort(key=lambda e: e.year_numeric)

        return TimelineResponse(
            title=data.get("title", "Historical Timeline"),
            dynasty=data.get("dynasty"),
            events=events,
            time_span=data.get("time_span"),
        )


def create_timeline_generator(llm_client=None) -> TimelineGeneratorAgent:
    """Factory function to create Timeline Generator Agent."""
    return TimelineGeneratorAgent(llm_client=llm_client)
