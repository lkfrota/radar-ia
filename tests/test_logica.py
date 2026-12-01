import json
from src.coletar import Item
from src import montar, pesos


def item(url, ader, nov, tema="agentes", fonte="F", desc=False):
    i = Item(url, "t", fonte, "artigo", descoberta=desc)
    i.aderencia, i.novidade, i.tema = ader, nov, tema
    return i


def test_cotas_e_vistos():
    itens = [item(f"u{n}", 9, 5) for n in range(10)] + [item(f"a{n}", 5, 6) for n in range(5)]
    itens.append(item("x", 3.5, 9, desc=True))  # abaixo do limiar adjacente, sem categoria
    itens.append(item("visto", 9, 9))
    sel = montar.selecionar(itens, {"temas": {}, "fontes": {}}, {"visto"})
    assert len(sel) == montar.TOTAL
    assert "visto" not in [i.url for i in sel]
    assert sum(i.categoria == "adjacente" for i in sel) >= 3


def test_exploratorio_so_descoberta():
    assert montar.categoria(item("a", 3, 9, desc=True)) == "exploratorio"
    assert montar.categoria(item("a", 3, 9, desc=False)) is None


def test_peso_dislike_reduz_nota():
    p = {"temas": {"agentes": -0.5}, "fontes": {}}
    assert montar.nota(item("a", 8, 8), p) < montar.nota(item("a", 8, 8), {"temas": {}, "fontes": {}})


def test_profundidade():
    assert montar.paragrafos_alvo(9) == "4 a 5 parágrafos"
    assert montar.paragrafos_alvo(6) == "2 a 3 parágrafos"
    assert montar.paragrafos_alvo(2) == "1 parágrafo"


def _fb(tmp_path, nome, url, acao):
    (tmp_path / nome).write_text(json.dumps({"url": url, "tema": "t", "fonte": "f", "acao": acao}))


def test_fonte_recebe_so_fracao_do_sinal(tmp_path):
    _fb(tmp_path, "1.json", "a", "fora_foco")
    _fb(tmp_path, "2.json", "b", "quero_mais")
    _fb(tmp_path, "3.json", "c", "futuro")
    p, pend, vistos = pesos.processar(tmp_path, {"temas": {}, "fontes": {}},
                                      [{"url": u} for u in "abcd"], [])
    assert p["temas"]["t"] == 0.08   # -0.15 + 0.15 + 0.08
    assert p["fontes"]["f"] == 0.03  # -0.05 + 0.05 + 0.03
    assert [x["url"] for x in pend] == ["d"] and sorted(vistos) == ["a", "b", "c"]
    assert not list(tmp_path.glob("*.json"))


def test_ja_conhecia_reduz_novidade(tmp_path):
    _fb(tmp_path, "1.json", "a", "ja_conhecia")
    p, _, _ = pesos.processar(tmp_path, {"temas": {}, "fontes": {}}, [], [])
    assert p["temas"] == {} and p["conhecido"] == {"t": 1}
    assert montar.nota(item("x", 8, 10, tema="t"), p) < montar.nota(item("x", 8, 10, tema="t"), {"temas": {}, "fontes": {}})


def test_feedback_legado(tmp_path):
    _fb(tmp_path, "1.json", "a", "like")
    p, _, vistos = pesos.processar(tmp_path, {"temas": {}, "fontes": {}}, [], [])
    assert p["temas"]["t"] == 0.08 and vistos == ["a"]


def test_falha_do_modelo_nao_derruba_rodada(monkeypatch):
    from src import modelo
    def quebra(*a, **k):
        raise RuntimeError("504 DEADLINE_EXCEEDED")
    monkeypatch.setattr(modelo, "FAKE", False)
    monkeypatch.setattr(modelo, "gerar_json", quebra)
    v = item("v", 9, 5); v.tipo = "video"; v.nota = 9
    a = item("a", 9, 5); a.texto = "corpo original do artigo"; a.nota = 7
    out = montar.redigir_lote([v, a])
    assert set(out) == {"v", "a"}
    assert "corpo original" in out["a"]["paragrafos"][0]


def test_fonte_arquivo_avisa_quando_velha(tmp_path, monkeypatch):
    from src import coletar
    from datetime import datetime, timedelta, timezone
    (tmp_path / "e.json").write_text(json.dumps({
        "atualizado": (datetime.now(timezone.utc) - timedelta(days=5)).isoformat(),
        "itens": [{"url": "u", "titulo": "t", "texto": "x"}]}))
    monkeypatch.setattr(coletar, "RAIZ", tmp_path)
    coletar.AVISOS.clear()
    itens, falhas = coletar.coletar_tudo([{"nome": "TB", "tipo": "arquivo", "arquivo": "e.json"}])
    assert [i.url for i in itens] == ["u"] and "5 dias" in falhas[0]["erro"]


def test_triagem_com_provedor_fora_nao_derruba_rodada(monkeypatch):
    from src import modelo, pontuar
    def quebra(*a, **k):
        raise RuntimeError("503 UNAVAILABLE")
    monkeypatch.setattr(modelo, "FAKE", False)
    monkeypatch.setattr(modelo, "gerar_json", quebra)
    monkeypatch.setattr(pontuar, "ADIADOS", [])
    assert pontuar.pontuar([item("a", 0, 0)], {}) == []
    assert pontuar.ADIADOS == ["1 itens sem nota"]


def test_modelo_alternativo_assume_quando_o_principal_cai(monkeypatch):
    from src import modelo
    usados = []
    def fake(m, *a):
        usados.append(m)
        if m == "lite":
            raise RuntimeError("503 UNAVAILABLE")
        return {"ok": 1}
    monkeypatch.setattr(modelo, "_gerar_com", fake)
    monkeypatch.setattr(modelo, "ALTERNATIVOS", ["flash"])
    assert modelo.gerar_json("p", {}, modelo="lite") == {"ok": 1}
    assert usados == ["lite", "flash"]


def test_item_sem_texto_nao_vai_ao_modelo(monkeypatch):
    """Sem texto o modelo só escrevia 'o conteúdo não foi lido' (página de 23/11/2026)."""
    from src import modelo
    enviados = []
    def falso(prompt, *a, **k):
        enviados.append(prompt)
        return [{"i": 0, "titulo": "T", "paragrafos": ["resumo"], "por_que_importa": "x"}]
    monkeypatch.setattr(modelo, "FAKE", False)
    monkeypatch.setattr(modelo, "gerar_json", falso)
    vazio = item("vazio", 9, 5); vazio.titulo = "SO-TITULO"; vazio.nota = 9
    cheio = item("cheio", 9, 5); cheio.texto = "corpo"; cheio.nota = 8
    out = montar.redigir_lote([vazio, cheio])
    assert len(enviados) == 1 and "SO-TITULO" not in enviados[0]
    assert out["cheio"]["paragrafos"] == ["resumo"]
    assert "Só o título" in out["vazio"]["paragrafos"][0]


def test_rss_prefere_texto_completo_e_le_pagina_se_curto(monkeypatch):
    from src import coletar
    longo = "palavra " * 200
    feed = f"""<?xml version="1.0"?><rss version="2.0" xmlns:content="http://purl.org/rss/1.0/modules/content/">
    <channel><title>x</title>
    <item><title>A</title><link>https://a</link><description>curto</description>
      <content:encoded><![CDATA[<p>{longo}</p>]]></content:encoded></item>
    <item><title>B</title><link>https://b</link><description>só a chamada</description></item>
    </channel></rss>"""
    class R:
        def __init__(self, t): self.text = t; self.content = t.encode(); self.headers = {"Content-Type": "text/html"}
    def get(url, *a, **k):
        return R(feed) if url == "https://feed" else R(f"<html><article>pagina {longo}</article></html>")
    monkeypatch.setattr(coletar, "_get", get)
    a, b = coletar.coletar_rss({"nome": "F", "url": "https://feed"}, 5)
    assert a.texto.startswith("palavra") and len(a.texto) > 500
    assert b.texto.startswith("pagina")


def test_repeticao_da_rodada():
    from src.main import precisa_rodar
    hoje = "2026-11-25"
    assert precisa_rodar({}, hoje)                                                    # 1ª rodada
    assert precisa_rodar({"dia": "2026-11-24", "triagem_ok": True, "tentativa": 1}, hoje)  # dia novo
    assert not precisa_rodar({"dia": hoje, "triagem_ok": True, "tentativa": 1}, hoje)   # já deu certo
    assert precisa_rodar({"dia": hoje, "triagem_ok": False, "tentativa": 2}, hoje)      # falhou, há tentativa
    assert not precisa_rodar({"dia": hoje, "triagem_ok": False, "tentativa": 3}, hoje)  # teto do dia


def test_variavel_vazia_usa_padrao(monkeypatch):
    """O workflow passa '' quando não simula falha; '' não pode apagar o modelo nem a reserva."""
    import importlib
    from src import modelo
    monkeypatch.setenv("GEMINI_MODEL_TRIAGEM", "")
    monkeypatch.setenv("GEMINI_ALTERNATIVOS", "")
    m = importlib.reload(modelo)
    assert m.MODELO_TRIAGEM == "gemini-flash-lite-latest" and m.ALTERNATIVOS == ["gemini-flash-latest"]
    monkeypatch.undo(); importlib.reload(modelo)


def test_triagem_suficiente():
    from src.main import triagem_suficiente
    assert triagem_suficiente(0, 0)        # nada coletado: não há o que repetir
    assert triagem_suficiente(48, 48)
    assert triagem_suficiente(24, 48)      # metade basta
    assert not triagem_suficiente(8, 48)   # 25/11/2026: lote de 40 caiu, o de 8 passou
    assert not triagem_suficiente(0, 30)


def test_avaliados_renovacao():
    from src.main import carregar_avaliados
    perfil = {"interesses": ["a"], "nao_interesses": []}
    d = carregar_avaliados({}, perfil, "2026-12-01")
    d["itens"] = {"velho": "2026-10-01", "recente": "2026-11-30"}
    d2 = carregar_avaliados(d, perfil, "2026-12-01")
    assert d2["itens"] == {"recente": "2026-11-30"}                  # memória limitada a 30 dias
    outro = carregar_avaliados(d2, {"interesses": ["b"], "nao_interesses": []}, "2026-12-01")
    assert outro["itens"] == {}                                      # perfil mudou: notas não valem


def test_rodada_nao_retria_itens_decididos(tmp_path, monkeypatch):
    """Ponta a ponta (sem rede): na 2ª rodada, itens já triados não voltam à triagem;
    item que a triagem não pontuou volta."""
    import shutil
    from src import main, coletar, pontuar, modelo
    for d in ("config", "templates"):
        shutil.copytree(main.RAIZ / d, tmp_path / d)
    (tmp_path / "estado").mkdir(); (tmp_path / "docs").mkdir(); (tmp_path / "feedback").mkdir()
    for f, v in (("pesos", {"temas": {}, "fontes": {}}), ("pendentes", []), ("vistos", [])):
        (tmp_path / f"estado/{f}.json").write_text(json.dumps(v))
    monkeypatch.setattr(main, "RAIZ", tmp_path)
    monkeypatch.setattr(modelo, "FAKE", True)
    coletados = [Item(f"u{n}", f"agentes de ia {n}", "F", "artigo", "texto") for n in range(20)]
    monkeypatch.setattr(coletar, "coletar_tudo", lambda f: (list(coletados), []))
    triados = []
    real = pontuar.pontuar
    def espia(itens, perfil):
        triados.append([i.url for i in itens])
        feitos = real(itens, perfil)
        return feitos[:-1] if len(triados) == 1 else feitos   # 1ª rodada: último item "falha"
    monkeypatch.setattr(pontuar, "pontuar", espia)
    main.rodar(); main.rodar()   # 2ª forçada: com 19 de 20 pontuados, `--se-preciso` dispensaria
    assert len(triados[0]) == 20 and triados[1] == ["u19"]
