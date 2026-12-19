"""Hugging Face'teki canlı demo sayfası.

Kendi bilgisayarında açmak için: pip install gradio && python app.py
"""
import sys
from pathlib import Path

import gradio as gr

sys.path.insert(0, str(Path(__file__).parent / "src"))
from smishing_tr.anonymize import anonymize  # noqa: E402
from smishing_tr.model import load, predict  # noqa: E402

MODEL = load()

EXAMPLES = [
    "PTT: Gönderiniz adres bilgisi eksik olduğu için depoda bekletilmektedir. Güncellemek için: ptt-kargotakip.xyz",
    "e-Devlet: Adınıza 2.450 TL tazminat ödemesi tanımlanmıştır. Başvuru için son gün bugün: bit.ly/3xYz",
    "Yurtiçi Kargo: 1234567890 takip numaralı gönderiniz dağıtıma çıkmıştır.",
    "482913 tek kullanımlık şifrenizdir. Bu şifreyi kimseyle paylaşmayınız.",
]


def classify(text: str):
    if not text.strip():
        return {}, [], ""
    res = predict(MODEL, text)
    p = res["smishing_prob"]
    weights = dict(res["explanation"])
    words = anonymize(text).split()
    highlighted = []
    for w in words:
        key = w.lower().strip(".,:;!?\"'")
        score = weights.get(key)
        highlighted.append((w + " ", None if score is None else ("şüpheli" if score > 0 else "güvenli")))
    verdict = "🚨 **Büyük ihtimalle dolandırıcı (smishing)**" if res["label"] == "smishing" else "✅ **Normal görünüyor**"
    return {"smishing": p, "normal": 1 - p}, highlighted, verdict


with gr.Blocks(title="Türkçe Smishing Dedektörü") as demo:
    gr.Markdown("# 📱 Türkçe Smishing Dedektörü\nŞüpheli SMS'i yapıştır, dolandırıcılık olup olmadığını ve "
                "hangi kelimelerin şüphe uyandırdığını gör. *Metin kaydedilmez.*")
    with gr.Row():
        with gr.Column():
            inp = gr.Textbox(label="SMS metni", lines=4, placeholder="Mesajı buraya yapıştır...")
            btn = gr.Button("Kontrol et", variant="primary")
            gr.Examples(EXAMPLES, inp)
        with gr.Column():
            verdict = gr.Markdown()
            probs = gr.Label(label="Olasılık")
            hl = gr.HighlightedText(label="Kelime katkıları", color_map={"şüpheli": "red", "güvenli": "green"})
    btn.click(classify, inp, [probs, hl, verdict])
    inp.submit(classify, inp, [probs, hl, verdict])
    gr.Markdown("⚠️ Bu bir araştırma prototipidir; kesin karar için resmi kanalları kontrol et. "
                "Kaynak kod ve veri seti: [github.com/esadozkan/smishing-tr](https://github.com/esadozkan/smishing-tr)")

if __name__ == "__main__":
    demo.launch()
