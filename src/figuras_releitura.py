"""Figuras dos exemplos da releitura das seções 2.3 a 2.5 (docs/releitura/giovani.tex).

Rodar da raiz do repositório:  python src/figuras_releitura.py
"""

from itertools import combinations
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch
import networkx as nx
import numpy as np
from matplotlib.ticker import FuncFormatter
from networkx.algorithms.community import modularity
from scipy.cluster.hierarchy import dendrogram, linkage
from scipy.spatial.distance import pdist, squareform

SAIDA = Path("results/figuras")
SAIDA.mkdir(parents=True, exist_ok=True)

AZUL = "#2F6DB5"
VERMELHO = "#B03A2E"
CINZA = "#9A9A9A"
TINTA = "#222222"
TINTA_2 = "#555555"

plt.rcParams.update({
    "font.size": 9,
    "axes.edgecolor": CINZA,
    "axes.labelcolor": TINTA_2,
    "xtick.color": TINTA_2,
    "ytick.color": TINTA_2,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "savefig.bbox": "tight",
})

# Desvios-padrão da Tabela 1 do artigo: ratio004 (liquidez) e turnover (faturamento).
SIGMA = np.array([1.201, 7580.559])
EMPRESAS = {
    "A": (1.0, 3000),
    "B": (2.0, 3100),
    "C": (1.1, 6000),
    "D": (2.1, 3200),
}
NOMES = list(EMPRESAS)
X = np.array([EMPRESAS[e] for e in NOMES])
Z = X / SIGMA


def num(x, casas=2):
    # Formato brasileiro: 3.000,00 e sinal de menos tipográfico.
    s = f"{x:,.{casas}f}".replace(",", "_").replace(".", ",").replace("_", ".")
    return s.replace("-", "−")


def dist(a, b, padronizada=True):
    i, j = NOMES.index(a), NOMES.index(b)
    M = Z if padronizada else X
    return float(np.linalg.norm(M[i] - M[j]))


def salvar(fig, nome):
    fig.savefig(SAIDA / f"{nome}.pdf")
    fig.savefig(SAIDA / f"{nome}.png", dpi=150)
    plt.close(fig)


def ponto(ax, x, y, rotulo, cor=TINTA, dx=0.0, dy=0.0, tam=7):
    ax.plot(x, y, "o", ms=tam, color=cor, mec="white", mew=1.5, zorder=3)
    ax.annotate(rotulo, (x, y), xytext=(dx, dy), textcoords="offset points",
                ha="center", va="center", fontsize=10, fontweight="bold", color=TINTA)


# Figura 1: o efeito da padronização (seção 2.3)
def figura_padronizacao(nome="releitura-padronizacao", figsize=(6.3, 3.0)):
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=figsize)
    abc = ["A", "B", "C"]

    # Escala original: mesma unidade nos dois eixos, então a liquidez some.
    for e, (dx, dy) in zip(abc, [(-9, -2), (9, -2), (-9, 0)]):
        x, y = EMPRESAS[e]
        ponto(ax1, x, y, e, dx=dx, dy=dy, tam=5)
    ax1.set_aspect("equal")
    ax1.set_xlim(1.5 - 1900, 1.5 + 1900)
    ax1.set_ylim(2600, 6400)
    ax1.set_xticks([])
    ax1.set_xlabel("liquidez (some nesta escala)")
    ax1.set_ylabel("faturamento")
    ax1.set_title("Sem padronizar", color=TINTA, fontsize=10)
    ax1.text(450, 3050, f"$D_{{AB}} \\approx$ {num(dist('A', 'B', False), 0)}", color=TINTA_2)
    ax1.text(450, 4500, f"$D_{{AC}} \\approx$ {num(dist('A', 'C', False), 0)}", color=TINTA_2)

    # Escala padronizada: cada eixo em desvios-padrão.
    za, zb, zc = (Z[NOMES.index(e)] for e in abc)
    for p, q in [(za, zb), (za, zc)]:
        ax2.plot([p[0], q[0]], [p[1], q[1]], color=CINZA, lw=1.5, zorder=1)
    ponto(ax2, *za, "A", dx=-10, dy=-4)
    ponto(ax2, *zb, "B", dx=10, dy=-4)
    ponto(ax2, *zc, "C", dx=-10, dy=3)
    ax2.text((za[0] + zb[0]) / 2, za[1] - 0.09, f"$D_{{AB}} \\approx$ {num(dist('A', 'B'))}",
             ha="center", color=TINTA_2)
    ax2.text((za[0] + zc[0]) / 2 + 0.06, (za[1] + zc[1]) / 2, f"$D_{{AC}} \\approx$ {num(dist('A', 'C'))}",
             ha="left", color=TINTA_2)
    ax2.set_aspect("equal")
    ax2.set_xlim(0.55, 1.95)
    ax2.set_ylim(0.2, 0.95)
    ax2.set_xlabel(r"liquidez / $\sigma_1$")
    ax2.set_ylabel(r"faturamento / $\sigma_2$")
    ax2.set_title("Padronizando", color=TINTA, fontsize=10)

    ax1.yaxis.set_major_formatter(FuncFormatter(lambda v, _: num(v, 0)))
    for eixo in (ax2.xaxis, ax2.yaxis):
        eixo.set_major_formatter(FuncFormatter(lambda v, _: num(v, 2).rstrip("0").rstrip(",")))

    fig.tight_layout(w_pad=2)
    salvar(fig, nome)


# Figura 2: Kruskal passo a passo e o dendrograma do single linkage (seção 2.4)
# Posições ilustrativas: na geometria real A, B e D ficam quase alinhados e as arestas se sobrepõem.
POS = {"C": np.array([0.0, 1.0]), "A": np.array([0.0, 0.0]),
       "B": np.array([-1.0, -0.6]), "D": np.array([1.0, -0.6])}
ROTULO_DESLOC = {"A": (11, 2), "B": (-10, 0), "C": (0, 10), "D": (10, 0)}


def arestas_ordenadas():
    return sorted(((dist(a, b), a, b) for a, b in combinations(NOMES, 2)))


def kruskal():
    pai = {e: e for e in NOMES}

    def raiz(e):
        while pai[e] != e:
            e = pai[e]
        return e

    passos = []
    for d, a, b in arestas_ordenadas():
        ra, rb = raiz(a), raiz(b)
        entra = ra != rb
        if entra:
            pai[ra] = rb
        passos.append((d, a, b, entra))
    return passos


def desenha_grafo(ax, arestas, titulo, rotulos_peso=True):
    for d, a, b, estilo in arestas:
        p, q = POS[a], POS[b]
        if estilo == "entra":
            ax.plot([p[0], q[0]], [p[1], q[1]], color=TINTA, lw=2.2, zorder=2)
        elif estilo == "fora":
            ax.plot([p[0], q[0]], [p[1], q[1]], color=VERMELHO, lw=1.2, ls=(0, (4, 3)), zorder=1)
        else:
            ax.plot([p[0], q[0]], [p[1], q[1]], color=CINZA, lw=1.0, zorder=1)
        if rotulos_peso:
            meio = (p + q) / 2
            ax.text(meio[0], meio[1], num(d), ha="center", va="center", fontsize=8, zorder=2.5,
                    color=TINTA_2, bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none"))
    for e in NOMES:
        ponto(ax, *POS[e], e, dx=ROTULO_DESLOC[e][0], dy=ROTULO_DESLOC[e][1])
    ax.set_aspect("equal")
    ax.set_xlim(-1.3, 1.3)
    ax.set_ylim(-0.85, 1.25)
    ax.axis("off")
    ax.set_title(titulo, color=TINTA, fontsize=9.5)


def figura_kruskal():
    passos = kruskal()
    fig, axs = plt.subplots(2, 2, figsize=(6.3, 4.6))

    desenha_grafo(axs[0, 0], [(d, a, b, "todas") for d, a, b, _ in passos],
                  "(a) Grafo completo: as 6 distâncias")
    desenha_grafo(axs[0, 1], [(d, a, b, "entra") for d, a, b, _ in passos[:2]],
                  "(b) Passos 1 e 2: entram {B, D} e {A, C}")
    desenha_grafo(axs[1, 0], [(d, a, b, "entra" if ok else "fora") for d, a, b, ok in passos],
                  "(c) Passo 3: entra {A, B}; as demais\nfechariam ciclo (tracejadas)")

    ax = axs[1, 1]
    condensada = squareform(np.array([[dist(a, b) for b in NOMES] for a in NOMES]), checks=False)
    ligacoes = linkage(condensada, method="single")
    dendrogram(ligacoes, labels=NOMES, ax=ax, color_threshold=0, above_threshold_color=TINTA)
    alturas = ligacoes[:, 2]
    ax.set_yticks(alturas)
    ax.set_yticklabels([num(h) for h in alturas])
    for h in alturas:
        ax.axhline(h, color=CINZA, lw=0.6, ls=":", zorder=0)
    ax.set_ylabel("distância da junção")
    ax.tick_params(axis="x", labelsize=10)
    ax.set_title("(d) Single linkage: as mesmas 3 junções", color=TINTA, fontsize=9.5)

    fig.tight_layout(h_pad=1.5, w_pad=1.5)
    salvar(fig, "releitura-kruskal")


# Grafo da MST em linha reta (esquemático), usado nas figuras 3 e 4
def desenha_caminho(ax, ordem, pesos, cores=None, larguras=None, anotacao=None, rotulo_aresta=None):
    xs = {e: i for i, e in enumerate(ordem)}
    for k, (a, b) in enumerate(zip(ordem, ordem[1:])):
        lw = larguras[k] if larguras else 2.0
        ax.plot([xs[a], xs[b]], [0, 0], color=TINTA, lw=lw, solid_capstyle="round", zorder=1)
        texto = rotulo_aresta[k] if rotulo_aresta else num(pesos[k])
        ax.text((xs[a] + xs[b]) / 2, 0.16, texto, ha="center", va="bottom", fontsize=8.5, color=TINTA_2)
    for e in ordem:
        cor = cores[e] if cores else TINTA
        ax.plot(xs[e], 0, "o", ms=15, color=cor, mec="white", mew=2, zorder=3)
        ax.text(xs[e], 0, e, ha="center", va="center", color="white", fontsize=9.5, fontweight="bold", zorder=4)
        if anotacao:
            ax.text(xs[e], -0.22, anotacao[e], ha="center", va="top", fontsize=8.5, color=TINTA_2)
    ax.set_xlim(-0.5, len(ordem) - 0.5)
    ax.set_ylim(-0.75, 0.5)
    ax.axis("off")


def mst():
    # Pesos arredondados em 2 casas, como nas contas do texto da releitura.
    G = nx.Graph()
    for d, a, b, ok in kruskal():
        if ok:
            d = round(d, 2)
            G.add_edge(a, b, dist=d, sim=1 / d)
    return G


def figura_instabilidade(nome="releitura-instabilidade", figsize=(5.0, 2.5)):
    G = mst()
    d = {e: G.degree(e) for e in NOMES}
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=figsize)

    ordem = ["C", "A", "B", "D"]
    pesos = [G[a][b]["dist"] for a, b in zip(ordem, ordem[1:])]
    destaque = {e: (VERMELHO if e in "AC" else TINTA) for e in NOMES}
    desenha_caminho(ax1, ordem, pesos, cores=destaque, anotacao={e: f"grau {d[e]}" for e in ordem})
    ax1.set_title(r"Árvore do exemplo ($D_{AB} = 0{,}83 < D_{BC} = 0{,}84$)", color=TINTA, fontsize=9.5)

    ordem2 = ["A", "C", "B", "D"]
    grau2 = {"A": 1, "C": 2, "B": 2, "D": 1}
    desenha_caminho(ax2, ordem2, None, cores=destaque, anotacao={e: f"grau {grau2[e]}" for e in ordem2},
                    rotulo_aresta=[num(G["A"]["C"]["dist"]), "< 0,83", num(G["B"]["D"]["dist"])])
    ax2.set_title(r"Se $D_{BC}$ fosse um pouco menor que 0,83", color=TINTA, fontsize=9.5)

    fig.tight_layout(h_pad=0.8)
    salvar(fig, nome)


# Figura 4: grau, força e modularidade com distância ou similaridade (seção 2.5)
def figura_medidas():
    G = mst()
    ordem = ["C", "A", "B", "D"]
    pares = list(zip(ordem, ordem[1:]))
    particao = [{"A", "C"}, {"B", "D"}]
    cor_com = {e: (AZUL if e in particao[0] else VERMELHO) for e in NOMES}

    fig, axs = plt.subplots(3, 1, figsize=(5.0, 4.6))

    forca = dict(G.degree(weight="dist"))
    desenha_caminho(axs[0], ordem, [G[a][b]["dist"] for a, b in pares],
                    anotacao={e: f"$d_{e}$ = {G.degree(e)}\n$s_{e}$ = {num(forca[e])}" for e in ordem})
    axs[0].set_title("(a) Grau e força (peso = distância)", color=TINTA, fontsize=9.5)

    for ax, peso, titulo in [(axs[1], "dist", "(b) Peso = distância $D_{ij}$, como no artigo"),
                             (axs[2], "sim", "(c) Peso = similaridade $1/D_{ij}$, nossa correção")]:
        w = [G[a][b][peso] for a, b in pares]
        larguras = [1 + 7 * v / max(w) for v in w]
        Q = modularity(G, particao, weight=peso)
        desenha_caminho(ax, ordem, w, cores=cor_com, larguras=larguras)
        ax.set_title(titulo, color=TINTA, fontsize=9.5)
        ax.text(1.5, -0.45, f"Q = {num(Q)} para a divisão {{A, C}} e {{B, D}}",
                ha="center", va="center", fontsize=9, color=TINTA)

    fig.tight_layout(h_pad=0.6)
    salvar(fig, "releitura-medidas")


# Versões no tamanho do slide 16:9 (slides/secoes/giovani.tex), com os mesmos números
def slides_kruskal():
    passos = kruskal()
    fig, axs = plt.subplots(1, 3, figsize=(5.6, 2.1))
    desenha_grafo(axs[0], [(d, a, b, "todas") for d, a, b, _ in passos], "(a) Todas as distâncias")
    desenha_grafo(axs[1], [(d, a, b, "entra") for d, a, b, _ in passos[:2]], "(b) Entram {B, D} e {A, C}")
    desenha_grafo(axs[2], [(d, a, b, "entra" if ok else "fora") for d, a, b, ok in passos],
                  "(c) Entra {A, B}; as tracejadas\nfechariam um ciclo")
    fig.tight_layout(w_pad=0.5)
    salvar(fig, "slides-kruskal")


def slides_dendrograma():
    fig, ax = plt.subplots(figsize=(2.6, 2.2))
    condensada = squareform(np.array([[dist(a, b) for b in NOMES] for a in NOMES]), checks=False)
    ligacoes = linkage(condensada, method="single")
    dendrogram(ligacoes, labels=NOMES, ax=ax, color_threshold=0, above_threshold_color=TINTA)
    alturas = ligacoes[:, 2]
    ax.set_yticks(alturas)
    ax.set_yticklabels([num(h) for h in alturas])
    for h in alturas:
        ax.axhline(h, color=CINZA, lw=0.6, ls=":", zorder=0)
    ax.set_ylabel("distância da junção")
    ax.tick_params(axis="x", labelsize=10)
    fig.tight_layout()
    salvar(fig, "slides-dendrograma")


def slides_grau_forca():
    G = mst()
    ordem = ["C", "A", "B", "D"]
    forca = dict(G.degree(weight="dist"))
    fig, ax = plt.subplots(figsize=(4.6, 1.3))
    desenha_caminho(ax, ordem, [G[a][b]["dist"] for a, b in zip(ordem, ordem[1:])],
                    anotacao={e: f"$d_{e}$ = {G.degree(e)}\n$s_{e}$ = {num(forca[e])}" for e in ordem})
    fig.tight_layout()
    salvar(fig, "slides-grau-forca")


def slides_modularidade():
    G = mst()
    ordem = ["C", "A", "B", "D"]
    pares = list(zip(ordem, ordem[1:]))
    particao = [{"A", "C"}, {"B", "D"}]
    cor_com = {e: (AZUL if e in particao[0] else VERMELHO) for e in NOMES}
    fig, axs = plt.subplots(1, 2, figsize=(5.6, 1.7))
    for ax, peso, titulo in [(axs[0], "dist", "Peso = distância $D_{ij}$ (artigo)"),
                             (axs[1], "sim", "Peso = similaridade $1/D_{ij}$")]:
        w = [G[a][b][peso] for a, b in pares]
        Q = modularity(G, particao, weight=peso)
        desenha_caminho(ax, ordem, w, cores=cor_com, larguras=[1 + 7 * v / max(w) for v in w])
        ax.set_title(titulo, color=TINTA, fontsize=9.5)
        ax.text(1.5, -0.45, f"Q = {num(Q)}", ha="center", va="center", fontsize=10,
                fontweight="bold", color=TINTA)
    fig.tight_layout(w_pad=1.5)
    salvar(fig, "slides-modularidade")


# Grafo didático com dois grupos (comunidade e Louvain em linguagem simples)
def grafo_turma():
    # Dois grupos de 5 vértices, um espelho do outro, ligados por uma única aresta (e1, d1).
    G = nx.Graph()
    internas = [(0, 1), (0, 2), (1, 2), (1, 3), (2, 3), (2, 4), (3, 4), (0, 4)]
    for lado in "ed":
        G.add_edges_from((f"{lado}{a}", f"{lado}{b}") for a, b in internas)
    G.add_edge("e1", "d1")
    ang = np.pi / 2 - np.arange(5) * 2 * np.pi / 5
    pos = {f"e{k}": np.array([np.cos(a), np.sin(a)]) * 0.7 for k, a in enumerate(ang)}
    pos.update({f"d{k}": np.array([2.6 - p[0], p[1]]) for k, p in enumerate(pos.values())})
    return G, pos


def desenha_turma(ax, G, pos, cores, titulo):
    for a, b in G.edges():
        ax.plot([pos[a][0], pos[b][0]], [pos[a][1], pos[b][1]], color=CINZA, lw=1.3, zorder=1)
    for v in G.nodes():
        ax.plot(*pos[v], "o", ms=11, color=cores[v], mec="white", mew=1.5, zorder=3)
    ax.set_aspect("equal")
    ax.set_xlim(-1.0, 3.6)
    ax.set_ylim(-1.0, 1.0)
    ax.axis("off")
    if titulo:
        ax.set_title(titulo, color=TINTA, fontsize=9.5)


def slides_comunidades():
    # Uma árvore, como a MST (sem ciclos): dois galhos ligados por uma única ponte fraca.
    G = nx.Graph()
    for lado in "ed":
        G.add_weighted_edges_from([(f"{lado}0", f"{lado}1", 1), (f"{lado}0", f"{lado}2", 1),
                                   (f"{lado}1", f"{lado}3", 1), (f"{lado}2", f"{lado}4", 1)])
    G.add_edge("e0", "d0", weight=0.3)
    esq = {"e0": (0.9, 0.0), "e1": (0.3, 0.45), "e2": (0.3, -0.45), "e3": (-0.3, 0.45), "e4": (-0.3, -0.45)}
    pos = {**{k: np.array(v) for k, v in esq.items()},
           **{"d" + k[1]: np.array([2.6 - v[0], v[1]]) for k, v in esq.items()}}
    comunidades = nx.community.louvain_communities(G, weight="weight", seed=42)
    grupo_esq = next(c for c in comunidades if "e0" in c)

    fig, ax = plt.subplots(figsize=(3.4, 1.7))
    for u, v, d in G.edges(data=True):
        forte = d["weight"] == 1
        ax.plot(*zip(pos[u], pos[v]), color=CINZA, lw=1.6 if forte else 0.8, ls="-" if forte else (0, (3, 2)),
                zorder=1)
    for v, p in pos.items():
        ax.plot(*p, "o", ms=10, color=AZUL if v in grupo_esq else VERMELHO, mec="white", mew=1.5, zorder=3)
    ax.text(0.3, -0.75, "galho: muitas\nligações dentro", ha="center", va="top", fontsize=8, color=TINTA_2)
    ax.text(2.3, -0.75, "galho: muitas\nligações dentro", ha="center", va="top", fontsize=8, color=TINTA_2)
    ax.annotate("uma ponte\nfraca para fora", xy=(1.3, 0.0), xytext=(1.3, 0.6), ha="center", va="bottom",
                fontsize=8, color=TINTA_2, arrowprops=dict(arrowstyle="-|>", color=TINTA_2, lw=0.8))
    ax.set_xlim(-0.55, 3.15)
    ax.set_ylim(-1.35, 1.1)
    ax.set_aspect("equal")
    ax.axis("off")
    fig.tight_layout()
    salvar(fig, "slides-comunidades")
    return comunidades


def slides_louvain():
    G, pos = grafo_turma()
    comunidades = nx.community.louvain_communities(G, seed=42)
    grupo_esq = next(c for c in comunidades if "e0" in c)
    fig, axs = plt.subplots(1, 3, figsize=(5.8, 1.75))

    # (1) Cada vértice sozinho na própria comunidade: cinza com contorno, sem cor de grupo.
    for a, b in G.edges():
        axs[0].plot([pos[a][0], pos[b][0]], [pos[a][1], pos[b][1]], color=CINZA, lw=1.0, zorder=1)
    for v in G.nodes():
        axs[0].plot(*pos[v], "o", ms=10, color="white", mec=TINTA, mew=1.3, zorder=3)
    axs[0].set_aspect("equal")
    axs[0].set_xlim(-1.0, 3.6)
    axs[0].set_ylim(-1.0, 1.0)
    axs[0].axis("off")
    axs[0].set_title("1. Cada um sozinho", color=TINTA, fontsize=9.5)

    # (2) Fase 1: cada vértice vai para o grupo vizinho que mais aumenta Q.
    cor = {v: (AZUL if v in grupo_esq else VERMELHO) for v in G.nodes()}
    desenha_turma(axs[1], G, pos, cor, "2. Cada um muda para\no grupo que mais sobe Q")

    # (3) Fase 2: cada grupo vira um vértice só.
    ax = axs[2]
    ax.plot([0.3, 2.3], [0, 0], color=CINZA, lw=1.3, zorder=1)
    for x, c in [(0.3, AZUL), (2.3, VERMELHO)]:
        ax.plot(x, 0, "o", ms=28, color=c, mec="white", mew=2, zorder=3)
    ax.set_aspect("equal")
    ax.set_xlim(-1.0, 3.6)
    ax.set_ylim(-1.0, 1.0)
    ax.axis("off")
    ax.set_title("3. Cada grupo vira\num vértice e repete", color=TINTA, fontsize=9.5)

    fig.tight_layout(w_pad=0.8)
    salvar(fig, "slides-louvain")


# Kruskal com 7 empresas no plano: o comprimento de cada segmento é a distância entre as duas empresas.
PONTOS7 = {"A": (0.0, 0.0), "B": (1.0, 0.8), "C": (1.5, -0.45), "D": (4.4, 0.35),
           "E": (5.3, -0.5), "F": (5.6, 0.9), "G": (2.9, 2.0)}
DESLOC7 = {"A": (-10, 0), "B": (-10, 4), "C": (0, -11), "D": (-11, 2), "E": (0, -11), "F": (10, 3), "G": (0, 10)}


def slides_kruskal7():
    nomes = list(PONTOS7)
    P = np.array([PONTOS7[e] for e in nomes])
    pares = sorted((float(np.linalg.norm(P[i] - P[j])), i, j) for i, j in combinations(range(len(nomes)), 2))

    # Kruskal: percorre as arestas em ordem e só aceita as que ligam dois grupos diferentes.
    grupo = list(range(len(nomes)))

    def raiz(i):
        while grupo[i] != i:
            i = grupo[i]
        return i

    aceitas, recusadas = [], []
    for d, i, j in pares:
        if len(aceitas) == len(nomes) - 1:
            break
        ri, rj = raiz(i), raiz(j)
        if ri != rj:
            grupo[ri] = rj
            aceitas.append((d, i, j))
        else:
            recusadas.append((d, i, j))

    fig, ax = plt.subplots(figsize=(5.6, 2.7))
    for d, i, j in recusadas:
        ax.plot(*zip(P[i], P[j]), color=VERMELHO, lw=1.1, ls=(0, (4, 3)), zorder=1)
    for ordem, (d, i, j) in enumerate(aceitas, start=1):
        ax.plot(*zip(P[i], P[j]), color=TINTA, lw=2.2, zorder=2)
        meio = (P[i] + P[j]) / 2
        ax.text(*meio, f"{ordem}º: {num(d)}", fontsize=7.5, ha="center", va="center", color=TINTA_2, zorder=4,
                bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none"))
    for k, e in enumerate(nomes):
        ponto(ax, *P[k], e, dx=DESLOC7[e][0], dy=DESLOC7[e][1])
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_xlim(-0.5, 6.1)
    ax.set_ylim(-0.85, 2.35)
    salvar(fig, "slides-kruskal7")
    return aceitas, recusadas


# O mesmo exemplo de 7 empresas, passo a passo (slide do Kruskal) e como dendrograma (slide do single linkage).
def kruskal7():
    nomes = list(PONTOS7)
    P = np.array([PONTOS7[e] for e in nomes])
    pares = sorted((float(np.linalg.norm(P[i] - P[j])), i, j) for i, j in combinations(range(len(nomes)), 2))
    grupo = list(range(len(nomes)))

    def raiz(i):
        while grupo[i] != i:
            i = grupo[i]
        return i

    passos = []                       # (distância, i, j, entrou?) na ordem em que o Kruskal examina
    for d, i, j in pares:
        if sum(ok for *_, ok in passos) == len(nomes) - 1:
            break
        ri, rj = raiz(i), raiz(j)
        if ri != rj:
            grupo[ri] = rj
        passos.append((d, i, j, ri != rj))
    return nomes, P, passos


def slides_kruskal_passos7():
    nomes, P, passos = kruskal7()
    aceitas_ate = [2, 4, 6]           # cada quadro mostra até a 2ª, a 4ª e a 6ª ligação aceita
    titulos = ["(a) Passos 1 e 2", "(b) Passos 3 e 4", "(c) Passos 5 e 6: a árvore"]
    fig, axs = plt.subplots(1, 3, figsize=(5.9, 1.9))
    for ax, limite, titulo in zip(axs, aceitas_ate, titulos):
        ordem = 0
        for d, i, j, ok in passos:
            if ok:
                ordem += 1
                if ordem > limite:
                    break
                ax.plot(*zip(P[i], P[j]), color=TINTA, lw=1.8, zorder=2)
                meio = (P[i] + P[j]) / 2
                ax.text(*meio, f"{ordem}º", fontsize=6.5, ha="center", va="center", color=TINTA_2, zorder=4,
                        bbox=dict(boxstyle="round,pad=0.1", fc="white", ec="none"))
            elif ordem < limite:
                # Recusada: só aparece se o Kruskal já a examinou antes de chegar ao limite do quadro.
                ax.plot(*zip(P[i], P[j]), color=VERMELHO, lw=1.0, ls=(0, (3, 2)), zorder=1)
        for k, e in enumerate(nomes):
            ax.plot(*P[k], "o", ms=4.5, color=TINTA, mec="white", mew=1, zorder=3)
            dx, dy = DESLOC7[e]
            ax.annotate(e, P[k], xytext=(dx * 0.7, dy * 0.7), textcoords="offset points", ha="center",
                        va="center", fontsize=7.5, fontweight="bold", color=TINTA)
        ax.set_aspect("equal")
        ax.axis("off")
        ax.set_xlim(-0.5, 6.1)
        ax.set_ylim(-0.85, 2.35)
        ax.set_title(titulo, color=TINTA, fontsize=8)
    fig.tight_layout(w_pad=0.3)
    salvar(fig, "slides-kruskal-passos7")


def slides_dendrograma7():
    nomes, P, _ = kruskal7()
    ligacoes = linkage(pdist(P), method="single")
    fig, ax = plt.subplots(figsize=(2.9, 2.3))
    den = dendrogram(ligacoes, labels=nomes, ax=ax, color_threshold=0, above_threshold_color=TINTA)
    alturas = ligacoes[:, 2]
    # Cada junção recebe o valor escrito em cima dela (as alturas são próximas demais para o eixo).
    ordem = {round(h, 6): k for k, h in enumerate(sorted(alturas), start=1)}
    for xs, ys in zip(den["icoord"], den["dcoord"]):
        ax.text((xs[1] + xs[2]) / 2, ys[1] + 0.04, f"{ordem[round(ys[1], 6)]}º", ha="center", va="bottom",
                fontsize=7.5, color=TINTA_2)
    ax.set_yticks([])
    ax.spines["left"].set_visible(False)
    ax.set_ylim(0, alturas.max() + 0.35)
    ax.set_ylabel("distância da junção")
    ax.tick_params(axis="x", labelsize=9)
    fig.tight_layout()
    salvar(fig, "slides-dendrograma7")
    return alturas


# O modelo de acaso da modularidade: cortar as arestas em pontas e religar por sorteio, mantendo a força.
def slides_pontas():
    # Empresas em linha, para nenhum desenho ter cruzamentos que pareçam ciclos.
    pos = {"D": np.array([0.0, 0.0]), "A": np.array([1.0, 0.0]), "B": np.array([2.0, 0.0]),
           "C": np.array([3.0, 0.0])}
    # Uma árvore, como a MST: sem ciclos.
    observada = [("D", "A"), ("A", "B"), ("B", "C")]
    # Uma religação sorteada possível, com as mesmas forças (escolhida também sem ciclos).
    sorteada = [("A", "B"), ("A", "C"), ("B", "D")]
    forca = {v: sum(v in e for e in observada) for v in pos}
    titulos = ["(a) Rede observada", "(b) Cortamos em pontas", "(c) Religamos ao acaso"]
    fig, axs = plt.subplots(1, 3, figsize=(5.9, 1.45))

    def vertices(ax, com_forca=True):
        for v, p in pos.items():
            ax.plot(*p, "o", ms=12, color=AZUL, mec="white", mew=1.5, zorder=3)
            ax.text(*p, v, ha="center", va="center", color="white", fontsize=7.5, fontweight="bold", zorder=4)
            if com_forca:
                ax.text(p[0], p[1] - 0.42, f"$s_{v}={forca[v]}$", ha="center", va="center", fontsize=7,
                        color=TINTA_2)

    def aresta(ax, u, v, curva=0.0):
        ax.add_patch(FancyArrowPatch(pos[u], pos[v], arrowstyle="-", color=TINTA, lw=1.5, zorder=1,
                                     connectionstyle=f"arc3,rad={curva}"))

    # (a) a rede observada
    for u, v in observada:
        aresta(axs[0], u, v)
    vertices(axs[0])

    # (b) cada aresta vira duas pontas, uma em cada vértice
    for u, v in observada:
        for a, b in [(u, v), (v, u)]:
            direcao = (pos[b] - pos[a]) / np.linalg.norm(pos[b] - pos[a])
            axs[1].plot(*zip(pos[a], pos[a] + 0.3 * direcao), color=VERMELHO, lw=2, zorder=1)
    vertices(axs[1])
    axs[1].text(1.5, 0.55, f"{2 * len(observada)} pontas no total ($2m$)", ha="center", fontsize=7,
                color=TINTA_2)

    # (c) uma religação sorteada: as forças continuam as mesmas; as ligações longas viram arcos
    aresta(axs[2], "A", "B")
    aresta(axs[2], "A", "C", curva=-0.45)
    aresta(axs[2], "B", "D", curva=-0.45)
    vertices(axs[2], com_forca=False)
    axs[2].text(1.5, -0.68, "mesmas forças de (a)", ha="center", fontsize=7, color=TINTA_2)

    for ax, titulo in zip(axs, titulos):
        ax.set_xlim(-0.4, 3.4)
        ax.set_ylim(-0.75, 0.95)
        ax.set_aspect("equal")
        ax.axis("off")
        ax.set_title(titulo, color=TINTA, fontsize=8.5)
    fig.tight_layout(w_pad=0.5)
    salvar(fig, "slides-pontas")


# Louvain numa árvore: dois galhos ligados por uma ponte fraca (peso = similaridade, como na nossa versão).
def slides_louvain_arvore():
    G = nx.Graph()
    for lado in "ed":
        G.add_weighted_edges_from([(f"{lado}0", f"{lado}1", 1), (f"{lado}0", f"{lado}2", 1),
                                   (f"{lado}1", f"{lado}3", 1), (f"{lado}2", f"{lado}4", 1)])
    G.add_edge("e0", "d0", weight=0.3)   # a ponte: ligação longa, ou seja, pouca similaridade
    esq = {"e0": (0.9, 0.0), "e1": (0.3, 0.45), "e2": (0.3, -0.45), "e3": (-0.3, 0.45), "e4": (-0.3, -0.45)}
    pos = {**{k: np.array(v) for k, v in esq.items()},
           **{"d" + k[1]: np.array([2.6 - v[0], v[1]]) for k, v in esq.items()}}
    comunidades = nx.community.louvain_communities(G, weight="weight", seed=42)
    grupo_esq = next(c for c in comunidades if "e0" in c)
    titulos = ["1. Cada um sozinho", "2. Mover: cada um vai para\no grupo vizinho que mais sobe Q",
               "3. Juntar: cada grupo vira\num vértice (pesos somados)"]
    fig, axs = plt.subplots(1, 3, figsize=(5.9, 1.9))

    def arestas(ax):
        for u, v, d in G.edges(data=True):
            ax.plot(*zip(pos[u], pos[v]), color=CINZA, lw=1.4 if d["weight"] == 1 else 0.6,
                    ls="-" if d["weight"] == 1 else (0, (3, 2)), zorder=1)

    arestas(axs[0])
    for p in pos.values():
        axs[0].plot(*p, "o", ms=8, color="white", mec=TINTA, mew=1.2, zorder=3)
    axs[0].text(1.3, -0.86, "peso 1 nos galhos; 0,3 na ponte", ha="center", fontsize=6.5, color=TINTA_2)
    arestas(axs[1])
    for v, p in pos.items():
        axs[1].plot(*p, "o", ms=8, color=AZUL if v in grupo_esq else VERMELHO, mec="white", mew=1, zorder=3)
    axs[2].plot([0.3, 2.3], [0, 0], color=CINZA, lw=0.6, ls=(0, (3, 2)), zorder=1)
    axs[2].text(1.3, 0.12, "0,3", ha="center", va="bottom", fontsize=7, color=TINTA_2)
    for x, c in [(0.3, AZUL), (2.3, VERMELHO)]:
        axs[2].plot(x, 0, "o", ms=22, color=c, mec="white", mew=2, zorder=3)
        # As 4 ligações internas (peso 1 cada) ficam guardadas dentro do vértice novo.
        axs[2].text(x, 0, "4", ha="center", va="center", color="white", fontsize=8, fontweight="bold", zorder=4)
    axs[2].text(1.3, -0.86, "dentro: 4 ligações de peso 1", ha="center", fontsize=6.5, color=TINTA_2)
    for ax, titulo in zip(axs, titulos):
        ax.set_xlim(-0.55, 3.15)
        ax.set_ylim(-0.98, 0.75)
        ax.set_aspect("equal")
        ax.axis("off")
        ax.set_title(titulo, color=TINTA, fontsize=8)
    fig.tight_layout(w_pad=0.6)
    salvar(fig, "slides-louvain-arvore")
    return comunidades


# Pontes entre grupos: uma MST com dezenas de pontos em quatro grupos bem separados.
def slides_pontes():
    rng = np.random.default_rng(42)
    centros = np.array([[0, 0], [4.2, 0.6], [1.6, 3.0], [5.6, 3.4]])
    P = np.vstack([c + rng.normal(scale=0.55, size=(18, 2)) for c in centros])
    rotulo = np.repeat(np.arange(len(centros)), 18)
    from scipy.sparse.csgraph import minimum_spanning_tree
    from scipy.spatial.distance import pdist, squareform
    T = minimum_spanning_tree(squareform(pdist(P))).tocoo()

    fig, ax = plt.subplots(figsize=(5.4, 2.6))
    for i, j in zip(T.row, T.col):
        ponte = rotulo[i] != rotulo[j]
        ax.plot(*zip(P[i], P[j]), color=VERMELHO if ponte else CINZA, lw=2.4 if ponte else 0.9,
                zorder=2 if ponte else 1)
    ax.scatter(P[:, 0], P[:, 1], s=7, color=AZUL, zorder=3, lw=0)
    ax.set_aspect("equal")
    ax.axis("off")
    salvar(fig, "slides-pontes")
    return int(sum(rotulo[i] != rotulo[j] for i, j in zip(T.row, T.col)))


if __name__ == "__main__":
    for d, a, b, ok in kruskal():
        print(f"{a}{b}: {d:.3f} {'entra' if ok else 'fora'}")
    G = mst()
    print("força:", {e: round(s, 3) for e, s in G.degree(weight="dist")})
    for peso in ("dist", "sim"):
        print(f"Q ({peso}):", round(modularity(G, [{"A", "C"}, {"B", "D"}], weight=peso), 3))
    figura_padronizacao()
    figura_kruskal()
    figura_instabilidade()
    figura_medidas()
    figura_padronizacao("slides-padronizacao", figsize=(5.6, 2.4))
    figura_instabilidade("slides-instabilidade", figsize=(4.6, 2.2))
    slides_kruskal()
    slides_dendrograma()
    slides_grau_forca()
    slides_modularidade()
    print("Louvain no grafo didático:", [sorted(c) for c in slides_comunidades()])
    slides_louvain()
    aceitas, recusadas = slides_kruskal7()
    print("Kruskal com 7 empresas:", len(aceitas), "aceitas,", len(recusadas), "recusadas")
    print("Pontes na MST de exemplo:", slides_pontes())
    slides_kruskal_passos7()
    slides_pontas()
    print("Louvain na árvore de exemplo:", [sorted(c) for c in slides_louvain_arvore()])
    print("Alturas do dendrograma (7 empresas):", np.round(slides_dendrograma7(), 2))
