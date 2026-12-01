"""Figuras no tamanho dos slides 16:9 (slides/secoes/*.tex).

Usa as mesmas contas dos notebooks 01 a 03. As partes demoradas (validação cruzada repetida) são lidas das tabelas
que os notebooks salvam em results/tabelas/, então os notebooks 02 e 03 precisam ter rodado antes.

Rodar da raiz do repositório:  python src/figuras_slides.py
"""

import random
from pathlib import Path

import igraph as ig
import matplotlib.pyplot as plt
import numpy as np
import polars as pl
from matplotlib.collections import LineCollection
from matplotlib.ticker import FuncFormatter, MultipleLocator
from scipy.sparse.csgraph import minimum_spanning_tree
from scipy.spatial.distance import pdist, squareform

SEED = 42
ARQUIVO = Path("data/Data Sheet 1/Replication code/smaller_dataset.csv")
TABELAS = Path("results/tabelas")
SAIDA = Path("results/figuras")
SAIDA.mkdir(parents=True, exist_ok=True)

AZUL = "#2F6DB5"
VERMELHO = "#B03A2E"
CINZA = "#9A9A9A"
TINTA = "#222222"

plt.rcParams.update({
    "font.size": 9,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "savefig.bbox": "tight",
})


def virgula(x, casas=1):
    return f"{x:.{casas}f}".replace(".", ",").replace("-", "−")


def salvar(fig, nome, png=False):
    # Figuras com milhares de pontos (a MST) ficam leves em PNG; as demais em PDF.
    fig.savefig(SAIDA / (f"{nome}.png" if png else f"{nome}.pdf"), dpi=300 if png else None)
    plt.close(fig)


# MST das empresas, como nos notebooks.
dados = pl.read_csv(ARQUIVO)
X = dados.select(dados.columns[2:21]).to_numpy().astype(float)
y = dados["status"].to_numpy()
n = len(y)
Z = (X - X.mean(axis=0)) / X.std(axis=0, ddof=1)
T = minimum_spanning_tree(squareform(pdist(Z))).tocoo()
g = ig.Graph(n=n, edges=list(zip(T.row.tolist(), T.col.tolist())))
ativa = y == 0


def desenha_mst(coords, nome):
    fig, ax = plt.subplots(figsize=(3.4, 3.4))
    segmentos = [(coords[a], coords[b]) for a, b in g.get_edgelist()]
    ax.add_collection(LineCollection(segmentos, colors="#B5B5B5", linewidths=0.25, zorder=1))
    ax.scatter(coords[ativa, 0], coords[ativa, 1], s=1.2, color=AZUL, lw=0, label="Ativa", zorder=2)
    ax.scatter(coords[~ativa, 0], coords[~ativa, 1], s=3, color=VERMELHO, lw=0, label="Default", zorder=3)
    ax.legend(loc="lower right", markerscale=4, frameon=False, fontsize=8)
    ax.set_axis_off()
    ax.set_aspect("equal")
    salvar(fig, nome, png=True)


# Figura 1 do artigo (layout de molas) e a nossa versão radial.
random.seed(SEED)
desenha_mst(np.array(g.layout_fruchterman_reingold(niter=1000).coords), "slides-mst-molas")
raiz = int(np.argmin(g.eccentricity()))
desenha_mst(np.array(g.layout_reingold_tilford_circular(root=[raiz]).coords), "slides-mst-radial")


# Contribuição 1: testes de permutação.
arestas = np.array(g.get_edgelist())
folha = np.array(g.degree()) == 1
rng = np.random.default_rng(SEED)


def ligacoes_dd(r):
    return int(np.sum((r[arestas[:, 0]] == 1) & (r[arestas[:, 1]] == 1)))


def dif_folhas(r):
    return r[folha].mean() - r[~folha].mean()


obs_a, obs_b = ligacoes_dd(y), dif_folhas(y)
nulo_a = np.array([ligacoes_dd(rng.permutation(y)) for _ in range(5000)])
nulo_b = np.array([dif_folhas(rng.permutation(y)) for _ in range(5000)])

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(5.8, 2.2))
ax1.hist(nulo_a, bins=range(nulo_a.min(), nulo_a.max() + 2), color=CINZA)
ax1.axvline(obs_a, color=VERMELHO, lw=2)
ax1.text(obs_a, ax1.get_ylim()[1] * 0.95, f" real: {obs_a}", color=VERMELHO, va="top")
ax1.set_xlim(0, obs_a * 1.4)
ax1.set_xlabel("Ligações entre duas empresas em default", fontsize=8)
ax1.set_yticks([])
ax1.spines["left"].set_visible(False)
ax1.set_title(f"(a) Vizinhos em default (acaso: {virgula(nulo_a.mean(), 0)})", loc="left", fontsize=9)

ax2.hist(100 * nulo_b, bins=40, color=CINZA)
ax2.axvline(100 * obs_b, color=VERMELHO, lw=2)
ax2.text(100 * obs_b, ax2.get_ylim()[1] * 0.95, f" real: {virgula(100 * obs_b)} p.p.", color=VERMELHO, va="top")
ax2.set_xlabel("Folhas menos demais (p.p.)", fontsize=8)
ax2.set_yticks([])
ax2.spines["left"].set_visible(False)
ax2.xaxis.set_major_formatter(FuncFormatter(lambda v, _: virgula(v, 0)))
ax2.set_title("(b) Default nas folhas", loc="left", fontsize=9)
fig.tight_layout(w_pad=2)
salvar(fig, "slides-permutacao")


# Contribuição 2: ganho de AUC nas 100 divisões (lido do notebook 02).
resumo = pl.read_csv(TABELAS / "02_ganho_auc.csv")
modelos = ["Logit", "LDA", "CART", "SVM"]
# Gráfico de floresta: um modelo por linha; círculo = ganho médio; barra = IC 95% corrigido.
fig, ax = plt.subplots(figsize=(5.8, 2.1))
for i, m in enumerate(modelos):
    y = len(modelos) - 1 - i
    r = resumo.filter(pl.col("modelo") == m).row(0, named=True)
    real = r["IC_corrigido_inf"] > 0
    cor = AZUL if real else CINZA
    ax.plot([r["IC_corrigido_inf"], r["IC_corrigido_sup"]], [y, y], color=cor, lw=5, solid_capstyle="round",
            zorder=3)
    ax.plot(r["ganho_medio"], y, "o", color="white", mec=cor, mew=2, ms=7, zorder=4)
    texto = (f"{'+' if r['ganho_medio'] > 0 else ''}{virgula(r['ganho_medio'], 2)}  "
             f"[{virgula(r['IC_corrigido_inf'], 2)}; {virgula(r['IC_corrigido_sup'], 2)}]")
    ax.text(4.3, y + 0.12, texto, va="center", fontsize=8, color=TINTA)
    ax.text(4.3, y - 0.22, "ganho real" if real else "sem ganho", va="center", fontsize=7.5,
            color=AZUL if real else CINZA, fontweight="bold" if real else "normal")
ax.axvline(0, color=TINTA, lw=0.9, ls="--", zorder=2)
ax.text(0, len(modelos) - 0.45, "sem ganho", ha="center", va="bottom", fontsize=7, color=TINTA)
ax.set_yticks(range(len(modelos)), modelos[::-1])
ax.tick_params(axis="y", length=0, labelsize=9)
ax.set_xlim(-3.5, 4)
ax.set_ylim(-0.6, len(modelos) - 0.3)
ax.xaxis.set_major_locator(MultipleLocator(1))
ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: virgula(v, 0)))
ax.set_xlabel("Ganho de AUC com a rede (pontos)")
ax.spines["left"].set_visible(False)
salvar(fig, "slides-ganho-auc")


# SBM contra Louvain (lido do notebook 03).
estrutura = pl.read_csv(TABELAS / "03_estrutura_comunidades.csv")
comp = pl.read_csv(TABELAS / "03_comparacoes.csv")
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(5.8, 2.2), gridspec_kw={"width_ratios": [1.1, 1]})

linhas_q = [("Louvain", "Louvain", TINTA),
            ("SSP (como na aula)", "SBM como na aula", VERMELHO),
            ("SSP (só positivos)", "SBM só positivos", AZUL)]
for j, (chave, rotulo, cor) in enumerate(linhas_q):
    q = estrutura.filter(pl.col("metodo") == chave)["Q"].item()
    ax1.barh(j, q, color=cor, height=0.6)
    ax1.text(max(q, 0) + 0.02, j, virgula(q, 2), va="center", fontsize=8)
ax1.set_yticks(range(3), [r for _, r, _ in linhas_q])
ax1.invert_yaxis()
ax1.set_xlim(-0.05, 1.15)
ax1.set_xlabel("Modularidade Q")
ax1.xaxis.set_major_formatter(FuncFormatter(lambda v, _: virgula(v, 1)))
ax1.set_title("(a) Estrutura na MST", loc="left", fontsize=9)

for i, m in enumerate(modelos):
    c = comp.filter((pl.col("modelo") == m) & (pl.col("comparacao") == "sbm_taxa - louvain_taxa")).row(0, named=True)
    ax2.plot([i, i], [c["IC_inf"], c["IC_sup"]], color=AZUL, lw=3, solid_capstyle="round")
    ax2.plot(i, c["diferenca"], "o", color="black", ms=3.5, zorder=3)
ax2.axhline(0, color="black", lw=0.7, ls="--")
ax2.set_xticks(range(4), modelos)
ax2.set_ylim(-5.5, 5.5)
ax2.yaxis.set_major_locator(MultipleLocator(2))
ax2.set_ylabel("AUC: SBM menos Louvain")
ax2.yaxis.set_major_formatter(FuncFormatter(lambda v, _: virgula(v, 0)))
ax2.set_title("(b) Previsão (IC 95%)", loc="left", fontsize=9)
fig.tight_layout(w_pad=1.5)
salvar(fig, "slides-sbm")

# Louvain: busca local que para num máximo local.
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(5.8, 2.2), gridspec_kw={"width_ratios": [1.15, 1]})

# (a) Ilustração: Q como função da divisão (eixo horizontal só ordena as divisões; é esquemático).
x = np.linspace(0, 10, 400)
q = 0.55 * np.exp(-((x - 2.6) / 1.1) ** 2) + 0.9 * np.exp(-((x - 7.4) / 1.0) ** 2) + 0.08
ax1.plot(x, q, color=TINTA, lw=1.5)
passos = np.array([0.6, 1.2, 1.8, 2.3, 2.6])
ax1.plot(passos, np.interp(passos, x, q), "o", color=AZUL, ms=4, zorder=3)
for a, b in zip(passos[:-1], passos[1:]):
    ax1.annotate("", xy=(b, np.interp(b, x, q)), xytext=(a, np.interp(a, x, q)),
                 arrowprops=dict(arrowstyle="->", color=AZUL, lw=1))
ax1.annotate("máximo local:\no Louvain para aqui", xy=(2.6, np.interp(2.6, x, q)), xytext=(2.6, 1.05),
             ha="center", fontsize=7.5, color=AZUL, arrowprops=dict(arrowstyle="-", color=AZUL, lw=0.6))
ax1.annotate("máximo global", xy=(7.4, np.interp(7.4, x, q)), xytext=(7.4, 1.13), ha="center", fontsize=7.5,
             color=VERMELHO, arrowprops=dict(arrowstyle="-", color=VERMELHO, lw=0.6))
ax1.set_ylim(0, 1.3)
ax1.set_xticks([])
ax1.set_yticks([])
ax1.set_xlabel("divisões possíveis $z$")
ax1.set_ylabel("$Q(z)$")
ax1.set_title("(a) A ideia", loc="left", fontsize=9)

# (b) Na MST real: Louvain com 20 sementes diferentes (peso = similaridade 1/D).
g_sim = g.copy()
g_sim.es["weight"] = [1 / w for w in T.data]
resultados = []
for semente in range(20):
    random.seed(semente)
    com = g_sim.community_multilevel(weights="weight")
    resultados.append((g_sim.modularity(com.membership, weights="weight"), len(com)))
Qs = np.array([r[0] for r in resultados])
Ks = np.array([r[1] for r in resultados])
ax2.plot(range(1, 21), Qs, "o", color=AZUL, ms=4)
ax2.set_xlabel("semente")
ax2.set_ylabel("Q encontrado")
ax2.set_xticks([1, 5, 10, 15, 20])
ax2.yaxis.set_major_formatter(FuncFormatter(lambda v, _: virgula(v, 4)))
ax2.set_title(f"(b) MST real: {len(set(np.round(Qs, 6)))} resultados diferentes", loc="left", fontsize=9)
fig.tight_layout(w_pad=1.8)
salvar(fig, "slides-louvain-local")
print(f"Louvain com 20 sementes: Q de {Qs.min():.4f} a {Qs.max():.4f}; de {Ks.min()} a {Ks.max()} comunidades")

print("Figuras salvas em", SAIDA)
