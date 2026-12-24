
import re, sys, unicodedata
from pathlib import Path
from difflib import SequenceMatcher
STOP_WORDS = {"bir","ve","veya","ile","icin","nedir","ne","nasil","mi","mu","mü","mı","ben","bana","sen","bu","su","şu","da","de","ya","yap","eder","ederim","acikla","hakkinda","bilgi","ver","misin"}

def app_root():
    if getattr(sys, "frozen", False): return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent

def normalize_text(value):
    value = value.lower().replace("ı", "i")
    value = unicodedata.normalize("NFKD", value)
    value = "".join(ch for ch in value if not unicodedata.combining(ch))
    value = value.replace("’", "'").replace("'", " ")
    value = re.sub(r"[^a-z0-9\s]", " ", value)
    return re.sub(r"\s+", " ", value).strip()

def tokens(value):
    return {w for w in normalize_text(value).split() if len(w)>1 and w not in STOP_WORDS}

def load_rex():
    data_file = app_root() / "data" / "train.txt"
    if not data_file.is_file(): raise FileNotFoundError("REX bilgi dosyasi bulunamadi: " + str(data_file))
    lines = data_file.read_text(encoding="utf-8-sig").splitlines()
    pairs, pending_question = [], None
    for line in lines:
        line = line.strip()
        if line.lower().startswith("kullanici:"): pending_question = line.split(":",1)[1].strip()
        elif line.lower().startswith("rex:") and pending_question:
            answer = line.split(":",1)[1].strip()
            if pending_question and answer: pairs.append((pending_question,answer))
            pending_question = None
    if not pairs: raise RuntimeError("data/train.txt icinde soru-cevap bulunamadi.")
    print(f"REX bilgi tabani yuklendi: {len(pairs)} soru-cevap")
    return pairs, {}, {}

def match_score(query, question):
    q,p = normalize_text(query),normalize_text(question)
    if not q or not p: return 0.0
    if q == p: return 1.0
    qt,pt = tokens(query),tokens(question)
    overlap = len(qt & pt)
    return (overlap/max(1,len(qt)))*0.62 + (overlap/max(1,len(qt|pt)))*0.20 + SequenceMatcher(None,q,p).ratio()*0.18

def find_knowledge_answer(knowledge, prompt):
    best_answer,best_score = None,0.0
    for question,answer in knowledge:
        score = match_score(prompt,question)
        if score > best_score: best_answer,best_score = answer,score
    threshold = 0.30 if len(tokens(prompt)) <= 1 else 0.25
    return best_answer if best_answer and best_score >= threshold else None

def generate_answer(knowledge, stoi, itos, prompt):
    prompt = prompt.strip()
    if not prompt: return "Bir mesaj yaz; sana yardimci olayim."
    normalized = normalize_text(prompt)
    greetings = {
        "merhaba":"Merhaba! Ben REX. Bugun sana nasil yardimci olabilirim?",
        "selam":"Selam! Nasil gidiyor? Sana nasil yardimci olayim?",
        "gunaydin":"Gunaydin! Umarim guzel bir gun geciriyorsundur.",
        "iyi aksamlar":"Iyi aksamlar! Sana nasil yardimci olabilirim?",
        "tesekkurler":"Rica ederim! Baska bir konuda yardim ister misin?",
        "tesekkur ederim":"Rica ederim! Yardimci olabildiysem ne mutlu bana."
    }
    if normalized in greetings: return greetings[normalized]
    if normalized in {"nasilsin","naber","ne haber"}: return "Iyiyim, tesekkur ederim! Sen nasilsin?"
    if normalized in {"gorusuruz","hosca kal","bye"}: return "Gorusuruz! Ihtiyacin olursa yine buradayim."
    answer = find_knowledge_answer(knowledge,prompt)
    if answer: return answer
    return "Bilgi bankamda bulamadim. Simdi internetten arastiriyorum..."

def main():
    knowledge,stoi,itos = load_rex()
    print("REX hazir. Cikmak icin /cikis yaz.")
    while True:
        prompt = input("\nSen: ").strip()
        if normalize_text(prompt) == "cikis": break
        print("REX:",generate_answer(knowledge,stoi,itos,prompt))

if __name__ == "__main__": main()
