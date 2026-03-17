"""
Poetry Analyzer Agent for CultureLens
Analyzes classical Chinese poetry (诗词): structure, rhyme, imagery, and cultural significance
"""

import json
import re
from typing import Optional, Dict
import os

from schemas.api_models import PoetryAnalysis, PoetryLine, HSKLevel
from rag.vector_store import get_vector_store
from agents.persona_config import get_agent_config, get_hsk_instruction


# ── Well-known poem database for mock and identification ──────────────────────

KNOWN_POEMS: Dict[str, Dict] = {
    "白日依山尽": {
        "title": "登鹳雀楼 (Ascending the Stork Tower)",
        "author": "王之涣 (Wang Zhihuan)",
        "dynasty": "Tang Dynasty (盛唐, 8th century)",
        "form": "Five-character quatrain (五言绝句)",
        "lines": [
            {
                "original": "白日依山尽",
                "pinyin": "bái rì yī shān jìn",
                "translation": "The white sun sinks behind the mountains",
                "tonal_pattern": "平仄平平仄",
                "notes": "\"White sun\" (白日) is a classical image for the setting sun. \"依\" conveys the sun leaning against the mountains as it descends — a vivid personification.",
            },
            {
                "original": "黄河入海流",
                "pinyin": "huáng hé rù hǎi liú",
                "translation": "The Yellow River flows into the sea",
                "tonal_pattern": "平平仄仄平",
                "notes": "Perfect parallel with line 1: both lines present grand natural imagery. The Yellow River (黄河) symbolizes the vastness of China and the unstoppable flow of time.",
            },
            {
                "original": "欲穷千里目",
                "pinyin": "yù qióng qiān lǐ mù",
                "translation": "If you wish to see a thousand miles further",
                "tonal_pattern": "仄平平仄仄",
                "notes": "\"千里目\" (thousand-mile gaze) — the desire to see beyond the horizon is both literal and metaphorical: the yearning for greater knowledge and perspective.",
            },
            {
                "original": "更上一层楼",
                "pinyin": "gèng shàng yī céng lóu",
                "translation": "Climb one more floor of the tower",
                "tonal_pattern": "仄仄仄平平",
                "notes": "The poem's most famous line. It became a proverb meaning \"to reach a higher level, you must make greater effort.\" Used constantly in modern Chinese to encourage self-improvement.",
            },
        ],
        "rhyme_scheme": "Lines 2 and 4 rhyme: 流 (liú) and 楼 (lóu) — both in the 尤 (yóu) rhyme group. This is a standard ABAB scheme for a jueju.",
        "literary_devices": [
            "Parallelism (对仗): Lines 1-2 mirror each other perfectly — sunset/river, mountain/sea, sinking/flowing",
            "Progression from concrete to abstract: The poem moves from physical scenery (lines 1-2) to philosophical insight (lines 3-4)",
            "Symbolism: The tower represents personal growth; each floor is a new level of understanding",
            "Contrast: The vastness of nature (horizontal river, vertical mountain) vs. the small human figure climbing",
        ],
        "theme": "Aspiration and the pursuit of broader perspective. The poem argues that to see further in life — whether literally or philosophically — one must be willing to climb higher, to put in more effort. It is about ambition tempered by humility before nature's grandeur.",
        "cultural_context": "Written at the Stork Tower (鹳雀楼) in present-day Shanxi province, one of the Four Great Towers of ancient China. Wang Zhihuan was a High Tang poet known for his frontier and landscape poetry. The Stork Tower overlooked the Yellow River — a view that inspired countless poets. This poem is one of the most memorized in Chinese education and is among the first poems Chinese children learn.",
        "appreciation": "In just 20 characters, Wang Zhihuan captures the entirety of a sunset, a river flowing to the sea, human aspiration, and a universal truth about effort and vision. The poem's genius lies in its simplicity: every Chinese person can quote 「欲穷千里目，更上一层楼」, and it remains as relevant today as it was 1,300 years ago. It is simultaneously a landscape painting, a philosophical meditation, and a motivational maxim.",
        "related_poems": [
            "凉州词 (Liangzhou Ci) by 王之涣 — another of his masterpieces about the frontier",
            "望岳 (Gazing at Mount Tai) by 杜甫 — a similar theme of climbing to gain perspective",
            "登高 (Ascending the Heights) by 杜甫 — a more melancholy take on viewing from above",
        ],
    },
    "床前明月光": {
        "title": "静夜思 (Quiet Night Thoughts)",
        "author": "李白 (Li Bai)",
        "dynasty": "Tang Dynasty (盛唐, 8th century)",
        "form": "Five-character quatrain (五言绝句)",
        "lines": [
            {
                "original": "床前明月光",
                "pinyin": "chuáng qián míng yuè guāng",
                "translation": "Before my bed, bright moonlight shines",
                "tonal_pattern": "平平平仄平",
                "notes": "The scene is set immediately: the poet lies in bed, unable to sleep, with moonlight streaming in. \"床\" may refer to a bed or a low sitting platform — scholars debate this.",
            },
            {
                "original": "疑是地上霜",
                "pinyin": "yí shì dì shàng shuāng",
                "translation": "I wonder if it is frost upon the ground",
                "tonal_pattern": "平仄仄仄平",
                "notes": "The moonlight is so bright and cold that it resembles frost. This confusion between light and frost creates a dreamlike, disorienting atmosphere — perfectly capturing the state between waking and sleeping.",
            },
            {
                "original": "举头望明月",
                "pinyin": "jǔ tóu wàng míng yuè",
                "translation": "I raise my head and gaze at the bright moon",
                "tonal_pattern": "仄平仄平仄",
                "notes": "The physical act of looking up triggers the emotional response. The moon is a universal symbol of reunion and nostalgia in Chinese culture (月亮 = 团圆).",
            },
            {
                "original": "低头思故乡",
                "pinyin": "dī tóu sī gù xiāng",
                "translation": "I lower my head and think of my homeland",
                "tonal_pattern": "平平平仄平",
                "notes": "The parallel actions — raising/lowering the head — mirror the shift from seeing to feeling. \"故乡\" (homeland) carries immense emotional weight in Chinese culture, where connection to one's birthplace is deeply valued.",
            },
        ],
        "rhyme_scheme": "Lines 1, 2, and 4 rhyme: 光 (guāng), 霜 (shuāng), 乡 (xiāng) — all in the 阳 (yáng) rhyme group. Three-line rhyme gives this short poem an especially musical quality.",
        "literary_devices": [
            "Metaphor: Moonlight compared to frost — both cold, white, and associated with loneliness",
            "Parallel structure: 举头/低头 (raise head/lower head) creates perfect physical and emotional symmetry",
            "Progression: sight → confusion → recognition → emotion — a complete emotional arc in four lines",
            "Imagistic simplicity: No ornate language, yet the images are vivid and universally understood",
        ],
        "theme": "Homesickness and nostalgia. The poem captures the universal human experience of lying awake at night, far from home, with the moon as the trigger for painful longing. It speaks to every person who has ever been separated from the people and places they love.",
        "cultural_context": "Li Bai (701-762 CE), known as the \"Poetry Immortal\" (诗仙), wrote this during his years of wandering across China. The moon in Chinese culture is deeply linked to family reunion — the Mid-Autumn Festival (中秋节) centers on gazing at the moon and thinking of loved ones. This poem is arguably the most famous Chinese poem ever written and is the first poem most Chinese children memorize.",
        "appreciation": "This poem's greatness lies in its perfect simplicity. With everyday words and common imagery, Li Bai distills an emotion that every human has felt into just 20 characters. The poem requires no footnotes, no historical knowledge, no literary training — a child understands it, and a scholar still marvels at it. After 1,300 years, whenever a Chinese person sees the moon, this poem comes to mind. That is the mark of true literary genius.",
        "related_poems": [
            "月下独酌 (Drinking Alone Under the Moon) by 李白 — the moon as a drinking companion",
            "望月怀远 (Gazing at the Moon, Longing from Afar) by 张九龄 — similar moon/nostalgia theme",
            "春江花月夜 (Spring River Flower Moon Night) by 张若虚 — the moon as cosmic symbol",
        ],
    },
    "春眠不觉晓": {
        "title": "春晓 (Spring Dawn)",
        "author": "孟浩然 (Meng Haoran)",
        "dynasty": "Tang Dynasty (盛唐, 8th century)",
        "form": "Five-character quatrain (五言绝句)",
        "lines": [
            {
                "original": "春眠不觉晓",
                "pinyin": "chūn mián bù jué xiǎo",
                "translation": "Spring sleep — I don't notice the dawn has come",
                "tonal_pattern": "平平仄仄仄",
                "notes": "The poem starts in mid-experience: the poet has overslept because spring nights are so comfortable. \"不觉\" (not noticing) suggests blissful unconsciousness.",
            },
            {
                "original": "处处闻啼鸟",
                "pinyin": "chù chù wén tí niǎo",
                "translation": "Everywhere I hear the chirping of birds",
                "tonal_pattern": "仄仄平平仄",
                "notes": "The birdsong is what awakens the poet. \"处处\" (everywhere) creates a sense of nature surrounding and enveloping the sleeper — spring is inescapable.",
            },
            {
                "original": "夜来风雨声",
                "pinyin": "yè lái fēng yǔ shēng",
                "translation": "Last night came the sound of wind and rain",
                "tonal_pattern": "仄平平仄平",
                "notes": "A shift backward in time — the poet remembers the storm from the night before. This introduces a note of unease beneath the pleasant morning.",
            },
            {
                "original": "花落知多少",
                "pinyin": "huā luò zhī duō shǎo",
                "translation": "How many blossoms have fallen, I wonder?",
                "tonal_pattern": "平仄平平仄",
                "notes": "The final question is poignant: beauty is fragile. The fallen petals represent the transience of spring, youth, and all beautiful things. The poet didn't see the petals fall — he can only guess how much beauty has been lost while he slept.",
            },
        ],
        "rhyme_scheme": "Lines 1, 2, and 4 share end sounds: 晓 (xiǎo), 鸟 (niǎo), 少 (shǎo) — all in the 篠 rhyme group, giving the poem a gentle, lilting quality.",
        "literary_devices": [
            "Temporal contrast: The poem shifts from present morning → remembered night → imagined loss, covering three timeframes in four lines",
            "Sensory progression: touch (the warmth of the bed) → hearing (birds, then remembered rain) → sight (imagined fallen petals)",
            "Understatement: The poem's philosophical depth is disguised as a casual morning observation",
            "Open-ended question: \"知多少\" invites the reader to wonder alongside the poet",
        ],
        "theme": "The beauty and transience of spring — and by extension, all beautiful things. What seems like a simple morning observation hides a deep awareness that beauty passes while we sleep, that time moves on whether or not we are paying attention. It is a gentle meditation on impermanence (无常).",
        "cultural_context": "Meng Haoran (689-740 CE) was one of the great nature poets of the Tang Dynasty. Unlike Li Bai or Du Fu, he never held office and lived as a reclusive scholar. This poem reflects his sensitivity to the natural world and his Daoist acceptance of change. It is one of the first poems every Chinese child memorizes — its simplicity makes it accessible, but its depth rewards a lifetime of rereading.",
        "appreciation": "This poem achieves something remarkable: it makes a universal human experience — waking up on a spring morning — into a meditation on the passage of time. The genius is in the last line: by asking how many flowers fell in the night, Meng Haoran transforms a pleasant morning into a moment of gentle sadness. We recognize the feeling: we slept through something beautiful, and we can never get it back. In Chinese aesthetics, this bittersweet awareness of impermanence (物是人非) is considered the highest form of beauty.",
        "related_poems": [
            "过故人庄 (Visiting an Old Friend's Farm) by 孟浩然 — rural simplicity and friendship",
            "送元二使安西 (Seeing Yuan Er Off to Anxi) by 王维 — another nature-loving Tang poet's farewell",
            "江南春 (Spring in Jiangnan) by 杜牧 — a later poet's spring landscape",
        ],
    },
    "红豆生南国": {
        "title": "相思 (Lovesickness)",
        "author": "王维 (Wang Wei)",
        "dynasty": "Tang Dynasty (盛唐, 8th century)",
        "form": "Five-character quatrain (五言绝句)",
        "lines": [
            {
                "original": "红豆生南国",
                "pinyin": "hóng dòu shēng nán guó",
                "translation": "Red beans grow in the southern lands",
                "tonal_pattern": "平仄平平仄",
                "notes": "Red beans (红豆, also called lovesickness beans 相思豆) are a traditional symbol of love and longing in Chinese culture. The warm south contrasts with the poet's likely northern location.",
            },
            {
                "original": "春来发几枝",
                "pinyin": "chūn lái fā jǐ zhī",
                "translation": "When spring comes, how many branches bloom?",
                "tonal_pattern": "平平仄仄平",
                "notes": "A seemingly casual question about nature that is really asking: \"Do you still think of me?\" Spring is the season of renewal and longing.",
            },
            {
                "original": "愿君多采撷",
                "pinyin": "yuàn jūn duō cǎi xié",
                "translation": "I hope you will gather many of them",
                "tonal_pattern": "仄平平仄仄",
                "notes": "\"君\" (you, my lord/friend) — the addressee is deliberately ambiguous. This could be a love poem, or a poem to a dear friend. Gathering the beans = cherishing the feeling of longing.",
            },
            {
                "original": "此物最相思",
                "pinyin": "cǐ wù zuì xiāng sī",
                "translation": "For this thing best evokes longing",
                "tonal_pattern": "仄仄仄平平",
                "notes": "The reveal: the red bean is not just a plant but a vessel for 相思 (mutual longing). The poem's title comes from this final word. By asking someone to gather beans, the poet is really saying: \"carry my love with you.\"",
            },
        ],
        "rhyme_scheme": "Lines 2 and 4 rhyme: 枝 (zhī) and 思 (sī) — a slant rhyme that creates a wistful, unresolved feeling matching the poem's theme of unfulfilled longing.",
        "literary_devices": [
            "Symbolism: Red beans as vessels of love and longing — a uniquely Chinese literary symbol",
            "Indirection: The poet never says 'I miss you' directly; instead, he asks the beloved to gather beans",
            "Understatement: Immense emotion expressed through a simple botanical observation",
            "Metonymy: The red bean stands for the entire emotion of lovesickness",
        ],
        "theme": "Love and longing across distance. The poem uses the red bean — a symbol every Chinese reader would recognize — to express deep emotion without ever saying it directly. It embodies the Chinese aesthetic preference for restraint in expressing feelings: the deepest love is shown not through dramatic declarations but through quiet, natural symbols.",
        "cultural_context": "Wang Wei (701-761 CE), known as the \"Poetry Buddha\" (诗佛), was a devout Buddhist, painter, and musician. Red beans (Abrus precatorius) have been symbols of love since ancient times. There is a legend that a woman waiting for her husband who went to war cried blood-red tears under a tree, which turned into red beans. This poem is so influential that \"红豆\" alone now means \"lovesickness\" in Chinese. The poem is frequently set to music and remains one of the most popular love poems in Chinese culture.",
        "appreciation": "In just 20 characters, Wang Wei creates a perfect love poem that never mentions love. The red bean does all the emotional work: it grows far away (like the beloved), it blooms in spring (like rekindled feelings), it can be gathered and kept (like memories). The poem's restraint is its power — by not saying \"I love you\" or \"I miss you,\" it says both more effectively than any direct statement could. This is the essence of classical Chinese aesthetics: 含蓄 (hán xù) — expressing the deepest feelings through implication rather than declaration.",
        "related_poems": [
            "九月九日忆山东兄弟 (Thinking of My Brothers on Double Ninth Day) by 王维 — longing for family",
            "长相思 (Endless Longing) by 白居易 — a more direct expression of lovesickness",
            "夜雨寄北 (Night Rain, Sent North) by 李商隐 — love letter as poem",
        ],
    },
    "日照香炉生紫烟": {
        "title": "望庐山瀑布 (Viewing the Waterfall at Mount Lu)",
        "author": "李白 (Li Bai)",
        "dynasty": "Tang Dynasty (盛唐, 8th century)",
        "form": "Seven-character quatrain (七言绝句)",
        "lines": [
            {
                "original": "日照香炉生紫烟",
                "pinyin": "rì zhào xiāng lú shēng zǐ yān",
                "translation": "Sunlight on Incense Burner Peak gives rise to purple mist",
                "tonal_pattern": "仄仄平平平仄平",
                "notes": "\"香炉\" (Incense Burner) is the name of a peak on Mount Lu. The sunlight hitting the mist creates purple-tinted clouds that resemble incense smoke — a visual pun on the peak's name.",
            },
            {
                "original": "遥看瀑布挂前川",
                "pinyin": "yáo kàn pù bù guà qián chuān",
                "translation": "From afar, the waterfall hangs like a curtain over the river",
                "tonal_pattern": "平平仄仄仄平平",
                "notes": "\"挂\" (hang) is the key word — from a distance, the waterfall appears to be a piece of white cloth hung against the cliff. This static image sets up the dynamic explosion in lines 3-4.",
            },
            {
                "original": "飞流直下三千尺",
                "pinyin": "fēi liú zhí xià sān qiān chǐ",
                "translation": "The torrent plunges straight down three thousand feet",
                "tonal_pattern": "平平仄仄平平仄",
                "notes": "\"飞流\" (flying current) and \"直下\" (straight down) — suddenly the water is alive, fierce, and powerful. \"三千尺\" (3,000 feet) is classic Li Bai hyperbole, enormous exaggeration to match the grandeur of the scene.",
            },
            {
                "original": "疑是银河落九天",
                "pinyin": "yí shì yín hé luò jiǔ tiān",
                "translation": "As if the Milky Way were falling from the ninth heaven",
                "tonal_pattern": "平仄平平仄仄平",
                "notes": "The most famous hyperbole in Chinese poetry. \"九天\" (ninth heaven) is the highest point in traditional Chinese cosmology. Li Bai compares a waterfall to the entire Milky Way crashing to earth — magnificent, absurd, and unforgettable.",
            },
        ],
        "rhyme_scheme": "Lines 1, 2, and 4 rhyme: 烟 (yān), 川 (chuān), 天 (tiān) — all in the 先 (xiān) rhyme group, giving the poem a soaring, open quality.",
        "literary_devices": [
            "Hyperbole (夸张): \"Three thousand feet\" and \"Milky Way falling\" — Li Bai's signature grand exaggeration",
            "Perspective shift: Far (遥看) → close (飞流直下) → cosmic (银河) — the viewpoint expands outward",
            "Synesthesia: visual (purple mist, white water) blends with kinetic (flying, plunging, falling)",
            "Climactic structure: Each line increases in intensity, culminating in the cosmic final image",
        ],
        "theme": "The sublime power of nature and the Romantic imagination. Li Bai doesn't just describe a waterfall — he transforms it into a cosmic event. The poem is about the human capacity to see the extraordinary in nature and to express wonder without restraint.",
        "cultural_context": "Mount Lu (庐山) in Jiangxi province is one of China's most celebrated mountains, inspiring centuries of poetry and painting. Li Bai visited around 725 CE during his years of wandering. His unrestrained imagination and love of grand natural scenery define the Romantic (浪漫主义) strain in Chinese poetry. This poem is one of the most taught in Chinese schools and has made Mount Lu's waterfall a must-see destination.",
        "appreciation": "This poem is pure Li Bai: grand, wild, and intoxicating. Where other poets might describe the waterfall carefully, Li Bai grabs the Milky Way out of the sky and hurls it down the cliff. The final image is so audacious that it shouldn't work — but it does, because Li Bai's conviction is absolute. This poem teaches an important lesson about Chinese aesthetics: sometimes the greatest truth is told through the greatest exaggeration.",
        "related_poems": [
            "早发白帝城 (Departing Baidi City at Dawn) by 李白 — another exuberant travel poem",
            "将进酒 (Bring the Wine!) by 李白 — his most famous drinking poem, equally hyperbolic",
            "题西林壁 (Written on the Wall at West Peak Temple) by 苏轼 — another Mount Lu poem, more philosophical",
        ],
    },
    "秦时明月汉时关": {
        "title": "出塞 (Beyond the Border)",
        "author": "王昌龄 (Wang Changling)",
        "dynasty": "Tang Dynasty (盛唐, 8th century)",
        "form": "Seven-character quatrain (七言绝句)",
        "lines": [
            {
                "original": "秦时明月汉时关",
                "pinyin": "qín shí míng yuè hàn shí guān",
                "translation": "The same moon of the Qin era, the same frontier passes of the Han",
                "tonal_pattern": "平平平仄仄平平",
                "notes": "A masterful opening: the moon and the border passes have not changed since the Qin (221 BCE) and Han (206 BCE) dynasties. War at the frontier is eternal. The technique of compressing two dynasties into one line is called \"互文\" (mutual reference).",
            },
            {
                "original": "万里长征人未还",
                "pinyin": "wàn lǐ cháng zhēng rén wèi huán",
                "translation": "Soldiers who marched ten thousand miles have not returned",
                "tonal_pattern": "仄仄平平平仄平",
                "notes": "\"万里\" — ten thousand li, an immense distance. \"人未还\" — they haven't come home. The simplicity is devastating: no adjectives, no drama, just the fact that the soldiers are gone.",
            },
            {
                "original": "但使龙城飞将在",
                "pinyin": "dàn shǐ lóng chéng fēi jiāng zài",
                "translation": "If only the Flying General of Dragon City were still here",
                "tonal_pattern": "仄仄平平平仄仄",
                "notes": "The \"Flying General\" (飞将) is Li Guang (李广), a legendary Han dynasty general so feared by the Xiongnu that they called him this. \"龙城\" is the Xiongnu stronghold he attacked. The poet invokes a past hero to criticize present military incompetence.",
            },
            {
                "original": "不教胡马度阴山",
                "pinyin": "bù jiào hú mǎ dù yīn shān",
                "translation": "He would never let the barbarian horses cross the Yin Mountains",
                "tonal_pattern": "仄仄平仄仄平平",
                "notes": "The Yin Mountains (阴山) were the northern defensive boundary. \"胡马\" (barbarian horses) represents invading northern nomads. The poem ends with a vision of security that the present age cannot provide.",
            },
        ],
        "rhyme_scheme": "Lines 1, 2, and 4 rhyme: 关 (guān), 还 (huán), 山 (shān) — all in the 删 (shān) rhyme group, giving the poem a grand, resonant tone.",
        "literary_devices": [
            "Mutual reference (互文): \"Qin moon, Han pass\" — both moon and pass belong to both eras",
            "Historical allusion (用典): The Flying General Li Guang represents ideal military leadership",
            "Anti-war sentiment through patriotic language: The poem is both proud and sorrowful",
            "Temporal compression: 1,000+ years compressed into line 1; vast distance in line 2",
        ],
        "theme": "The eternal tragedy of frontier warfare and the longing for competent leadership. The poem mourns soldiers who never return while criticizing the current military commanders by idealizing a past hero. It is simultaneously patriotic, anti-war, and politically critical.",
        "cultural_context": "Wang Changling (698-757 CE) was known as the \"Sage of Seven-Character Quatrains\" (七绝圣手). The Tang Dynasty was frequently at war along its northern and western borders. Border poetry (边塞诗) was a major genre, blending martial pride with grief for the soldiers who suffered. This poem is considered the finest border poem in Chinese literature and is widely taught as an example of how poetry can be both patriotic and critical of power.",
        "appreciation": "This poem compresses centuries of history, thousands of miles of distance, and the fate of countless soldiers into 28 characters. The first line alone is a miracle of compression — in seven characters, it evokes over a thousand years of frontier warfare. The poem's power comes from its unsaid implications: if we still need a hero like Li Guang, then the current generals are failing, and soldiers are dying for nothing. It is a protest poem disguised as a patriotic ballad.",
        "related_poems": [
            "从军行 (Song of the Army) by 王昌龄 — his series of frontier war poems",
            "凉州词 (Song of Liangzhou) by 王翰 — another famous border poem",
            "塞下曲 (Songs from Below the Frontier) by 卢纶 — night scenes at the border",
        ],
    },
    "月落乌啼霜满天": {
        "title": "枫桥夜泊 (Mooring at Night by Maple Bridge)",
        "author": "张继 (Zhang Ji)",
        "dynasty": "Tang Dynasty (中唐, 8th century)",
        "form": "Seven-character quatrain (七言绝句)",
        "lines": [
            {
                "original": "月落乌啼霜满天",
                "pinyin": "yuè luò wū tí shuāng mǎn tiān",
                "translation": "The moon sets, crows cry, frost fills the sky",
                "tonal_pattern": "仄仄平平平仄平",
                "notes": "Three images in rapid succession: setting moon, crying crows, cold frost. Every detail signals coldness, darkness, and loneliness. The rhythm is staccato — each image hits like a drumbeat.",
            },
            {
                "original": "江枫渔火对愁眠",
                "pinyin": "jiāng fēng yú huǒ duì chóu mián",
                "translation": "River maples and fishing lanterns accompany my sorrowful sleep",
                "tonal_pattern": "平平平仄仄平平",
                "notes": "\"对\" (facing, accompanying) is the key word — the poet lies awake, facing the dim lights. \"愁眠\" (sorrowful sleep) is an oxymoron: he is too sorrowful to truly sleep. The fishing lanterns are the only warmth in a cold world.",
            },
            {
                "original": "姑苏城外寒山寺",
                "pinyin": "gū sū chéng wài hán shān sì",
                "translation": "Outside the city of Gusu, Cold Mountain Temple",
                "tonal_pattern": "平平平仄平平仄",
                "notes": "\"姑苏\" is the ancient name for Suzhou. \"寒山寺\" (Cold Mountain Temple) — the name itself carries the poem's chill. This line establishes place with cinematic precision, zooming out from the boat to the city to the temple on the hill.",
            },
            {
                "original": "夜半钟声到客船",
                "pinyin": "yè bàn zhōng shēng dào kè chuán",
                "translation": "At midnight, the bell's sound reaches the traveler's boat",
                "tonal_pattern": "仄仄平平仄仄平",
                "notes": "The midnight bell breaks the silence and reaches the poet in his boat. \"客船\" (traveler's boat) — the word \"客\" (guest/stranger) reminds us the poet is far from home. The bell connects two lonely points in the darkness: the temple and the boat.",
            },
        ],
        "rhyme_scheme": "Lines 1, 2, and 4 rhyme: 天 (tiān), 眠 (mián), 船 (chuán) — all in the 先 (xiān) rhyme group, creating a wistful, lingering sound.",
        "literary_devices": [
            "Sensory layering: visual (moon, flames) → auditory (crows, bell) → tactile (frost, cold)",
            "Sound reaching through darkness: The midnight bell crossing the distance is a sound-image of extraordinary power",
            "Atmosphere through accumulation: Every single detail adds to the mood of lonely autumn travel",
            "Named place as emotion: 寒山 (Cold Mountain) is both literal name and emotional description",
        ],
        "theme": "The loneliness of travel and the solace found in unexpected beauty. The poem builds an atmosphere of cold, dark isolation, then pierces it with a temple bell — a sound that is simultaneously melancholy and comforting. It asks: in the darkest, coldest hour, what reaches us?",
        "cultural_context": "Zhang Ji wrote this poem around 756 CE, possibly while fleeing the An Lushan Rebellion that devastated the Tang Dynasty. The poem's fame made Hanshan Temple in Suzhou one of China's most visited sites. Every New Year's Eve, thousands gather at the temple to hear the midnight bell, reenacting the poem. The bridge (枫桥, Maple Bridge) became a tourist destination solely because of these 28 characters.",
        "appreciation": "This is one of the most atmospheric poems in Chinese literature. Zhang Ji achieves something filmmakers spend millions on: a complete sensory world built from words alone. The genius is in the final line — the midnight bell crossing the water to reach a lonely traveler. It is both the loneliest sound in the world and a form of connection: someone is awake in the darkness, ringing a bell, and the sound finds you. This poem made a temple and a bridge immortal.",
        "related_poems": [
            "夜雨寄北 (Night Rain, Sent North) by 李商隐 — another night poem of separation",
            "山行 (Mountain Walk) by 杜牧 — autumn travel in a different mood",
            "泊秦淮 (Mooring on the Qinhuai River) by 杜牧 — another boat-at-night poem",
        ],
    },
}


class PoetryAnalyzerAgent:
    """
    Agent that analyzes classical Chinese poetry (诗词).

    Steps:
    1. Identify the poem (title, author, dynasty, form)
    2. Provide line-by-line analysis (pinyin, translation, tonal pattern, literary notes)
    3. Explain rhyme scheme, literary devices, and themes
    4. Place the poem in cultural and historical context
    5. Offer an overall appreciation and related poems for further study
    """

    def __init__(self, llm_client=None):
        self.llm_client = llm_client
        self.vector_store = get_vector_store()
        self.config = get_agent_config("poetry_analyzer")

    # ── Public API ────────────────────────────────────────────────────────

    def analyze(
        self,
        text: str,
        title: Optional[str] = None,
        author: Optional[str] = None,
        hsk_level: HSKLevel = HSKLevel.HSK3,
    ) -> PoetryAnalysis:
        """Analyze a classical Chinese poem."""
        text = text.strip()

        rag_results = self._retrieve_poetry_context(text)
        rag_context = self._format_rag_results(rag_results)

        if self.llm_client:
            data = self._generate_with_llm(text, title, author, rag_context, hsk_level)
        else:
            data = self._generate_mock_analysis(text, title, author, hsk_level)

        return self._build_response(data, title, author)

    # ── RAG retrieval ─────────────────────────────────────────────────────

    def _retrieve_poetry_context(self, text: str, n_results: int = 3) -> list:
        try:
            return self.vector_store.search(
                f"{text} 诗词 唐诗 宋词 古诗", n_results=n_results
            )
        except Exception as e:
            print(f"Poetry RAG retrieval error: {e}")
            return []

    def _format_rag_results(self, results: list) -> str:
        if not results:
            return "No additional poetry context available."
        formatted = "=== POETRY BACKGROUND ===\n"
        for i, r in enumerate(results, 1):
            content = r.get("content", "")
            source = r.get("metadata", {}).get("source", "Unknown")
            formatted += f"\n[Source {i}: {source}]\n{content}\n"
        return formatted

    # ── LLM generation ────────────────────────────────────────────────────

    def _generate_with_llm(
        self, text: str, title: Optional[str], author: Optional[str],
        rag_context: str, hsk_level: HSKLevel,
    ) -> Dict:
        hsk_instruction = get_hsk_instruction(hsk_level.value)
        prompt = self._build_prompt(text, title, author, rag_context, hsk_instruction)

        try:
            response = self.llm_client.chat.completions.create(
                model=os.getenv("LLM_MODEL", "gpt-4"),
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "You are an expert Chinese classical poetry scholar and teacher. "
                            "Analyze the given poem with precision and enthusiasm. "
                            "ALL text MUST be in ENGLISH. You may include Chinese terms in parentheses. "
                            "Provide accurate pinyin with proper tone marks."
                        ),
                    },
                    {"role": "user", "content": prompt},
                ],
                temperature=self.config["temperature"],
                max_tokens=self.config["max_tokens"],
                timeout=90,
            )
            raw = response.choices[0].message.content
            return self._parse_llm_response(raw, text, title, author, hsk_level)
        except Exception as e:
            print(f"Poetry LLM error: {e}")
            return self._generate_mock_analysis(text, title, author, hsk_level)

    def _build_prompt(
        self, text: str, title: Optional[str], author: Optional[str],
        rag_context: str, hsk_instruction: str,
    ) -> str:
        meta = ""
        if title:
            meta += f"Title: {title}\n"
        if author:
            meta += f"Author: {author}\n"

        return f"""Analyze the following classical Chinese poem.

Poem text:
{text}
{meta}
{rag_context}

{hsk_instruction}

Return a JSON object with this exact structure:
{{
  "title": "Poem title (Chinese + English)",
  "author": "Poet name (Chinese + English)",
  "dynasty": "Dynasty/period",
  "form": "Poetry form (e.g., Five-character quatrain 五言绝句)",
  "lines": [
    {{
      "original": "Original Chinese line",
      "pinyin": "Pinyin with tone marks",
      "translation": "English translation of this line",
      "tonal_pattern": "Tonal pattern using 平仄",
      "notes": "2-3 sentences about imagery, allusions, literary devices in this line"
    }}
  ],
  "rhyme_scheme": "Description of the rhyme pattern",
  "literary_devices": ["Device 1: explanation", "Device 2: explanation"],
  "theme": "Central theme explained in 3-4 sentences",
  "cultural_context": "Historical and cultural context in 3-5 sentences",
  "appreciation": "Why this poem is significant, in 3-5 sentences",
  "related_poems": ["Poem 1 by Author — reason", "Poem 2 by Author — reason"]
}}

Split lines at punctuation marks (，。！？；). Each clause is a separate line.
ALL descriptions MUST be in English. Include Chinese terms in parentheses where helpful."""

    def _parse_llm_response(
        self, raw: str, text: str, title: Optional[str],
        author: Optional[str], hsk_level: HSKLevel,
    ) -> Dict:
        if not raw or not raw.strip():
            return self._generate_mock_analysis(text, title, author, hsk_level)
        try:
            json_start = raw.find("{")
            json_end = raw.rfind("}") + 1
            if json_start != -1 and json_end > json_start:
                parsed = json.loads(raw[json_start:json_end])
                if isinstance(parsed, dict) and parsed.get("lines"):
                    return parsed
        except (json.JSONDecodeError, ValueError) as e:
            print(f"Poetry JSON parsing error: {e}")
        return self._generate_mock_analysis(text, title, author, hsk_level)

    # ── Mock data ─────────────────────────────────────────────────────────

    def _generate_mock_analysis(
        self, text: str, title: Optional[str], author: Optional[str],
        hsk_level: HSKLevel,
    ) -> Dict:
        """Return rich mock data for known poems, or a generic analysis."""
        # Try to match by first line
        for first_line, poem_data in KNOWN_POEMS.items():
            if first_line in text:
                return poem_data

        # Generic fallback — split poem into lines and provide basic analysis
        return self._build_generic_analysis(text, title, author)

    def _build_generic_analysis(
        self, text: str, title: Optional[str], author: Optional[str],
    ) -> Dict:
        """Build a basic analysis for any unrecognized poem."""
        raw_lines = re.split(r"[，。！？；\n]+", text)
        raw_lines = [l.strip() for l in raw_lines if l.strip()]

        lines = []
        for line_text in raw_lines:
            char_count = len(line_text)
            lines.append({
                "original": line_text,
                "pinyin": "(pinyin not available in mock mode)",
                "translation": "(translation not available in mock mode)",
                "tonal_pattern": "平" * char_count,
                "notes": f"This {char_count}-character line uses classical Chinese grammar. Connect to an LLM for detailed analysis of its imagery and literary devices.",
            })

        char_count = len(raw_lines[0]) if raw_lines else 5
        if char_count <= 5:
            form = f"Five-character verse (五言)"
        elif char_count <= 7:
            form = f"Seven-character verse (七言)"
        else:
            form = "Irregular verse (杂言)"

        if len(raw_lines) <= 4:
            form += " quatrain (绝句)"
        elif len(raw_lines) <= 8:
            form += " regulated verse (律诗)"
        else:
            form += " ancient-style poem (古体诗)"

        return {
            "title": title or f"Classical Poem ('{text[:10]}...')",
            "author": author or "Unknown poet",
            "dynasty": "Unknown (connect LLM for identification)",
            "form": form,
            "lines": lines,
            "rhyme_scheme": "Connect to an LLM for detailed rhyme analysis.",
            "literary_devices": [
                "Classical Chinese poetry uses parallelism (对仗), allusion (用典), and tonal patterns (平仄)",
                "Connect to an LLM for specific literary device analysis of this poem",
            ],
            "theme": f"This poem explores themes common in classical Chinese poetry. For a detailed thematic analysis, connect to a language model.",
            "cultural_context": "Classical Chinese poetry spans thousands of years and reflects the philosophical, aesthetic, and emotional concerns of Chinese civilization. Each poem is a window into its historical moment.",
            "appreciation": "This poem follows the conventions of classical Chinese verse. For a full appreciation of its artistry, linguistic precision, and cultural significance, use the LLM-powered analysis mode.",
            "related_poems": None,
        }

    # ── Build response ────────────────────────────────────────────────────

    def _build_response(
        self, data: Dict, title: Optional[str] = None, author: Optional[str] = None,
    ) -> PoetryAnalysis:
        lines = []
        for ln in data.get("lines", []):
            try:
                lines.append(PoetryLine(
                    original=ln.get("original", ""),
                    pinyin=ln.get("pinyin", ""),
                    translation=ln.get("translation", ""),
                    tonal_pattern=ln.get("tonal_pattern"),
                    notes=ln.get("notes"),
                ))
            except Exception as e:
                print(f"Error parsing poetry line: {e}")

        return PoetryAnalysis(
            title=data.get("title", title or "Unknown Poem"),
            author=data.get("author", author or "Unknown"),
            dynasty=data.get("dynasty", "Unknown"),
            form=data.get("form", "Classical poem"),
            lines=lines,
            rhyme_scheme=data.get("rhyme_scheme"),
            literary_devices=data.get("literary_devices", []),
            theme=data.get("theme", ""),
            cultural_context=data.get("cultural_context", ""),
            appreciation=data.get("appreciation", ""),
            related_poems=data.get("related_poems"),
        )


def create_poetry_analyzer(llm_client=None) -> PoetryAnalyzerAgent:
    """Factory function to create Poetry Analyzer Agent."""
    return PoetryAnalyzerAgent(llm_client=llm_client)
