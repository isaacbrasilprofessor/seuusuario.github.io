"""Atualiza a aba Escrita do site com os textos publicados no Substack.

Lê o feed RSS do Substack e reescreve o trecho do index.html entre
<!-- ESCRITA:INICIO --> e <!-- ESCRITA:FIM -->. Roda todo dia pelo
GitHub Actions (.github/workflows/atualizar-escrita.yml) e também pode
ser executado à mão:  python scripts/atualizar_escrita.py
"""
import html
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from pathlib import Path

FEED = "https://isaacbrasil.substack.com/feed"
PAGINA = Path(__file__).resolve().parent.parent / "index.html"
INICIO, FIM = "<!-- ESCRITA:INICIO -->", "<!-- ESCRITA:FIM -->"
MESES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho",
         "agosto", "setembro", "outubro", "novembro", "dezembro"]


def texto_limpo(valor, limite=180):
    t = re.sub(r"<[^>]+>", " ", html.unescape(valor or ""))
    t = re.sub(r"\s+", " ", t).strip()
    if len(t) > limite:
        t = t[:limite].rsplit(" ", 1)[0].rstrip(",.;:") + "…"
    return t[:1].upper() + t[1:]


def montar_cartoes(xml_bytes):
    raiz = ET.fromstring(xml_bytes)
    cartoes = []
    for item in raiz.iter("item"):
        titulo = texto_limpo(item.findtext("title"), 200)
        link = (item.findtext("link") or "").strip()
        if not titulo or not link.startswith("https://"):
            continue
        resumo = texto_limpo(item.findtext("description"))
        data = parsedate_to_datetime(item.findtext("pubDate"))
        quando = f"{data.day} de {MESES[data.month - 1]} de {data.year}"
        img = item.find("enclosure")
        img_url = img.get("url") if img is not None else ""
        e = lambda s: html.escape(s, quote=True)
        capa = (f'<img src="{e(img_url)}" alt="" loading="lazy">' if img_url
                else '<span class="e-capa-vazia" aria-hidden="true">“</span>')
        cartoes.append(
            f'''      <a class="e-card" href="{e(link)}" target="_blank" rel="noopener">
        <div class="e-capa">{capa}</div>
        <div class="e-corpo">
          <time datetime="{data:%Y-%m-%d}">{quando}</time>
          <h3>{e(titulo)}</h3>
          <p>{e(resumo)}</p>
          <span class="e-ler">Ler no Substack</span>
        </div>
      </a>''')
    return cartoes


def main():
    req = urllib.request.Request(FEED, headers={"User-Agent": "Mozilla/5.0 (site-isaacbrasil)"})
    with urllib.request.urlopen(req, timeout=30) as r:
        cartoes = montar_cartoes(r.read())
    if not cartoes:
        sys.exit("Nenhum texto encontrado no feed; página mantida como está.")
    pagina = PAGINA.read_text(encoding="utf-8")
    i, f = pagina.index(INICIO) + len(INICIO), pagina.index(FIM)
    novo = pagina[:i] + "\n" + "\n".join(cartoes) + "\n      " + pagina[f:]
    if novo != pagina:
        PAGINA.write_text(novo, encoding="utf-8", newline="\n")
        print(f"Aba Escrita atualizada com {len(cartoes)} textos.")
    else:
        print("Nada mudou.")


if __name__ == "__main__":
    main()
