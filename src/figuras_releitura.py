"""Figuras dos exemplos da releitura das seções 2.3 a 2.5 (docs/releitura/giovani.tex).

Rodar da raiz do repositório:  python src/figuras_releitura.py
"""

from itertools import combinations
from pathlib import Path

import matplotlib.pyplot as plt
import networkx as nx
import numpy as np
from matplotlib.ticker import FuncFormatter
from networkx.algorithms.community import modularity
from scipy.cluster.hierarchy import dendrogram, linkage
from scipy.spatial.distance import squareform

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
    G, pos = grafo_turma()
    comunidades = nx.community.louvain_communities(G, seed=42)
    cor = {v: (AZUL if "e0" in comunidades[0] else VERMELHO) if v in comunidades[0]
           else (VERMELHO if "e0" in comunidades[0] else AZUL) for v in G.nodes()}
    fig, ax = plt.subplots(figsize=(3.4, 1.6))
    desenha_turma(ax, G, pos, cor, None)
    ax.annotate("muitas ligações\ndentro", xy=(0, -0.75), ha="center", va="top", fontsize=8.5, color=TINTA_2)
    ax.annotate("muitas ligações\ndentro", xy=(2.6, -0.75), ha="center", va="top", fontsize=8.5, color=TINTA_2)
    ax.annotate("uma só\npara fora", xy=(1.3, 0.22), xytext=(1.3, 0.75), ha="center", va="bottom",
                fontsize=8.5, color=TINTA_2, arrowprops=dict(arrowstyle="-|>", color=TINTA_2, lw=0.8))
    ax.set_ylim(-1.45, 1.0)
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
