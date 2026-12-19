# Variantes : compléments pour les sections 4 et 6

Rédaction : Önder Akyüz. Brouillon à relire, budget : 0,5 page en tout. Les chiffres viennent
de `results/raw/variants.csv` (7 040 exécutions, Apple M2 Pro, 16 Go) ; les deux méthodes de
référence y sont relancées, donc ces chiffres ne se mélangent pas avec ceux de la section 6,
mesurés sur une autre machine. Figures : `results/figures/variants/`.

## Pour la section 4

**Variantes.** Chacune des quatre variantes modifie un seul élément d'une méthode de base, ce
qui permet d'attribuer la différence mesurée à cet élément. *Priorités avec redémarrages*
relance la planification par priorités avec jusqu'à 20 ordres tirés au hasard et garde la
solution la moins coûteuse. *LNS* (recherche à grand voisinage) est une recherche locale :
elle part d'une solution par priorités, puis, pendant 100 tours, replanifie 4 agents en
gardant les autres fixes, et accepte le résultat s'il n'augmente pas le coût. *CBS glouton*
trie l'arbre de contraintes par nombre de conflits au lieu du coût : c'est une recherche
gloutonne du meilleur d'abord, qui perd la garantie d'optimalité. *CBS à heuristique exacte*
remplace la distance de Manhattan par la distance réelle au but, calculée par un parcours en
largeur ; elle reste admissible et cohérente, et domine Manhattan.

Lignes à ajouter au tableau :

| Méthode | Complète | Optimale | Taille de la recherche |
|---|---|---|---|
| Priorités avec redémarrages | non | non | jusqu'à 20 · k recherches espace-temps |
| LNS | non | non | solution initiale + 100 tours de 4 recherches |
| CBS glouton | non | non | arbre de contraintes, en profondeur vers les nœuds sans conflit |
| CBS, heuristique exacte | oui (si une solution existe) | oui | comme CBS, niveau bas mieux guidé |

## Pour la section 6

**Variantes (figure 3).** Sur les 1 220 instances, la planification par priorités en résout
996 (82 %) ; avec les redémarrages, 1 144 (94 %), soit 148 de ses 204 échecs récupérés. CBS
glouton en résout 1 162 (95 %) contre 871 (71 %) pour CBS : il résout 215 des 229 instances
où CBS dépasse la limite de temps, en développant 2 % de ses nœuds sur les instances
communes. Le prix est la qualité. Sur les 837 instances dont l'optimum est connu et que les
quatre méthodes non optimales résolvent toutes, l'écart moyen à l'optimum est de 2,8 % pour
les priorités, 1,1 % pour CBS glouton, 0,3 % avec les redémarrages et 0,08 % pour LNS, qui
atteint l'optimum dans 92 % des cas, en 5 ms en médiane. L'heuristique exacte, elle, réduit
de 35 % les nœuds développés par CBS (rien avec 10 % d'obstacles, la moitié avec 30 %), mais
ne résout qu'une instance de plus (872) : le coût de CBS vient de la taille de l'arbre de
contraintes, pas de la recherche du niveau bas. Aucune des 7 040 exécutions n'a produit de
solution invalide.

**À ajouter aux limites.** CBS glouton n'est pas complet : il dépasse la limite de temps sur
58 instances, dont 41 sur la grille 8×8, et son écart atteint 47 % dans le pire cas. LNS et
les redémarrages héritent de l'incomplétude des priorités : ils résolvent exactement les
mêmes instances, celles où au moins un des 20 ordres essayés donne une solution.

## Légende proposée

**Figure 3.** Taux de solutions valides des variantes et de leurs deux méthodes de base, en
fonction du nombre d'agents (`variants/success_rate.pdf`).

## Usage de l'IA

Phrase proposée pour la déclaration demandée par le sujet, pour l'interface et les variantes :

> L'interface Pygame et les quatre variantes ont été développées avec l'aide de l'assistant
> Claude (Anthropic). Nous avons vérifié que les quatre méthodes de départ donnent exactement
> les mêmes résultats avant et après l'ajout, relancé les deux méthodes de base sur la même
> machine que les variantes, et recalculé chaque nombre cité à partir des données brutes.
