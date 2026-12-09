"""Gera o index.html local do MITRE ATT&CK Enterprise a partir da base oficial em STIX.

Uso:
    python -I gerar.py <caminho/enterprise-attack.json>

A base oficial fica em:
    https://raw.githubusercontent.com/mitre-attack/attack-stix-data/master/enterprise-attack/enterprise-attack.json
"""
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

AQUI = Path(__file__).resolve().parent
MAX_EXEMPLOS = 15


def ext_id(o):
    for r in o.get("external_references", []):
        if r.get("source_name") == "mitre-attack":
            return r.get("external_id"), r.get("url")
    return None, None


def limpa(txt):
    if not txt:
        return ""
    txt = re.sub(r"\(Citation:[^)]*\)", "", txt)
    txt = re.sub(r"\[([^\]]+)\]\((?:https?://)?[^)]*\)", r"\1", txt)
    txt = re.sub(r"<code>(.*?)</code>", r"`\1`", txt, flags=re.S)
    txt = re.sub(r"</?[a-zA-Z][^>]*>", "", txt)
    txt = re.sub(r"[ \t]+\n", "\n", txt)
    return txt.strip()


def ativo(o):
    return not o.get("revoked") and not o.get("x_mitre_deprecated")


def main(caminho):
    bundle = json.load(open(caminho, encoding="utf-8"))
    objs = bundle["objects"]
    por_id = {o["id"]: o for o in objs}

    colecao = next(o for o in objs if o["type"] == "x-mitre-collection")
    matriz = next(o for o in objs if o["type"] == "x-mitre-matrix")

    taticas = []
    for ref in matriz["tactic_refs"]:
        t = por_id[ref]
        tid, url = ext_id(t)
        taticas.append({
            "id": tid, "nome": t["name"], "short": t["x_mitre_shortname"],
            "desc": limpa(t.get("description")), "url": url,
        })

    tecnicas = {}
    for o in objs:
        if o["type"] != "attack-pattern" or not ativo(o):
            continue
        tid, url = ext_id(o)
        if not tid:
            continue
        tecnicas[o["id"]] = {
            "id": tid, "nome": o["name"], "url": url,
            "desc": limpa(o.get("description")),
            "taticas": [k["phase_name"] for k in o.get("kill_chain_phases", [])
                        if k.get("kill_chain_name") == "mitre-attack"],
            "plat": o.get("x_mitre_platforms", []),
            "sub": bool(o.get("x_mitre_is_subtechnique")),
            "deteccao_txt": limpa(o.get("x_mitre_detection")),
            "mitig": [], "det": [], "ex": [], "n_ex": 0,
        }

    analiticos = {o["id"]: o for o in objs if o["type"] == "x-mitre-analytic"}

    for r in objs:
        if r["type"] != "relationship" or not ativo(r):
            continue
        alvo = tecnicas.get(r["target_ref"])
        if not alvo:
            continue
        fonte = por_id.get(r["source_ref"])
        if not fonte or not ativo(fonte):
            continue
        rt = r["relationship_type"]
        fid, furl = ext_id(fonte)
        if rt == "mitigates" and fonte["type"] == "course-of-action":
            alvo["mitig"].append({"id": fid, "nome": fonte["name"], "url": furl,
                                  "desc": limpa(r.get("description"))})
        elif rt == "detects" and fonte["type"] == "x-mitre-detection-strategy":
            an = []
            for aref in fonte.get("x_mitre_analytic_refs", []):
                a = analiticos.get(aref)
                if a and ativo(a):
                    an.append({"plat": a.get("x_mitre_platforms", []),
                               "desc": limpa(a.get("description"))})
            alvo["det"].append({"id": fid, "nome": fonte["name"], "url": furl, "an": an})
        elif rt == "uses" and fonte["type"] in ("intrusion-set", "malware", "tool", "campaign"):
            alvo["n_ex"] += 1
            alvo["ex"].append({"id": fid, "nome": fonte["name"], "url": furl,
                               "tipo": fonte["type"], "desc": limpa(r.get("description"))})

    # subtécnicas ligadas ao pai pelo prefixo do ID (T1234.001 -> T1234)
    por_tid = {t["id"]: t for t in tecnicas.values()}
    saida = []
    for t in tecnicas.values():
        t["mitig"].sort(key=lambda m: m["id"] or "")
        t["ex"].sort(key=lambda e: (e["tipo"] != "intrusion-set", e["nome"].lower()))
        t["ex"] = t["ex"][:MAX_EXEMPLOS]
        t["pai"] = t["id"].split(".")[0] if t["sub"] else None
        saida.append(t)
    saida.sort(key=lambda t: t["id"])
    for t in saida:
        if t["pai"] and t["pai"] not in por_tid:
            t["pai"] = None

    dados = {
        "versao": colecao.get("x_mitre_version"),
        "modificado": colecao.get("modified", "")[:10],
        "taticas": taticas,
        "tecnicas": saida,
    }

    modelo = (AQUI / "modelo.html").read_text(encoding="utf-8")
    js = json.dumps(dados, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    html = modelo.replace("/*__DADOS__*/null", js)
    destino = AQUI / "index.html"
    destino.write_text(html, encoding="utf-8")

    n_sub = sum(1 for t in saida if t["sub"])
    print(f"ATT&CK v{dados['versao']}: {len(taticas)} táticas, {len(saida) - n_sub} técnicas, "
          f"{n_sub} subtécnicas -> {destino} ({destino.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
