# 6. Évaluation expérimentale

Rédaction : Çağlar Fidan. Version finale pour le rapport : environ 670 mots, tableau
compris, soit environ 1,5 page avec les deux figures. Elle intègre
`6_complement_memoire_makespan.md` et la partie « Pour la section 6 » de `variantes.md`. Les
chiffres de l'expérience principale viennent de `results/raw/full.csv`, ceux des variantes
de `results/raw/variants.csv` ; les deux ne sont jamais mélangés dans une même comparaison.

## 6.1 Protocole

Les instances sont générées à partir de graines fixées, sur des grilles de 8×8, 16×16 et
32×32 contenant 10, 20 ou 30 % d'obstacles, avec dix instances par configuration. Les
départs et les buts sont tirés dans la plus grande région connexe. Le nombre d'agents
augmente de 2 à 30 jusqu'à ce que la méthode échoue sur les dix instances ; les valeurs non
testées comptent comme des échecs. Chaque exécution dispose de 60 secondes, dans un
processus séparé. L'expérience principale compte 4 100 exécutions ; les variantes ont été
évaluées sur les mêmes 1 220 instances dans une seconde expérience, avec leurs méthodes de
base relancées sur la même machine.

Chaque solution est contrôlée par un validateur indépendant des algorithmes. La qualité est
l'écart de la somme des coûts à l'optimum trouvé par CBS ; lorsque CBS échoue, la référence
est la somme des plus courts chemins individuels, une borne inférieure qui surestime
l'écart. Temps et nœuds sont des médianes sur les exécutions réussies.

## 6.2 Résultats

**Validité.** Aucune des 9 920 exécutions des méthodes coordonnées n'a produit de solution
invalide, et A\* joint et CBS trouvent la même somme des coûts sur les 381 instances qu'ils
résolvent tous deux. Sans coordination, A\* indépendant n'est valide que dans 83 % des cas
avec deux agents, et 8 % avec huit.

**Passage à l'échelle (figures 1 et 2).** A\* joint cède le premier : selon la grille, il ne
résout plus la moitié des instances au-delà de 3 à 10 agents, car avec dix agents chaque
nœud développé génère en médiane près de 80 000 successeurs. CBS reste optimal jusqu'à 30
agents sur la grille 32×32 la moins encombrée, mais son temps croît de plusieurs ordres de
grandeur avec les conflits, et les obstacles accentuent cet effet. La planification par
priorités est la plus robuste sur les grandes grilles : sur 32×32, elle résout au moins 60 %
des instances avec 30 agents, en moins de 100 ms en médiane.

**Qualité.** Sur les 828 instances résolues par CBS et par les priorités, ces dernières
atteignent l'optimum dans 56 % des cas, avec un écart moyen de 2,8 % et au plus 39 %. Le
makespan distingue peu les méthodes : celui des priorités n'est plus long que dans 11 % des
cas, et parfois plus court, car CBS ne minimise pas ce critère.

**Variantes (tableau 1).** Changer un seul élément d'une méthode déplace le compromis. Les
redémarrages récupèrent 148 des 204 échecs des priorités ; LNS, qui améliore une première
solution par priorités en replanifiant quatre agents à la fois, atteint l'optimum dans 92 %
des cas en 5 ms en médiane. CBS glouton résout 215 des 229 instances où CBS dépasse la
limite, au prix de l'optimalité. L'heuristique exacte réduit de 35 % les nœuds développés
sans résoudre davantage d'instances : le coût de CBS vient de la taille de l'arbre de
contraintes.

| Méthode | Résolues (sur 1 220) | Écart moyen | Optimum atteint |
|---|---|---|---|
| Priorités | 996 | 2,8 % | 56 % |
| Priorités avec redémarrages | 1 144 | 0,3 % | 83 % |
| LNS | 1 144 | 0,08 % | 92 % |
| CBS glouton | 1 162 | 1,1 % | 75 % |
| CBS | 871 | 0 % | par construction |
| CBS, heuristique exacte | 872 | 0 % | par construction |

**Mémoire.** Les méthodes fondées sur les priorités restent sous 20 Mo. CBS et ses variantes
conservent les chemins de tous les nœuds ouverts et montent jusqu'à 2,2 Go ; A\* joint
occupe en médiane 1,9 Go lorsqu'il atteint la limite de temps, et jusqu'à 3,9 Go.

**Limites.** Pour beaucoup d'agents, la baisse apparente du temps de CBS vient de ce que
seules les instances faciles sont encore résolues. CBS ne peut pas prouver qu'une instance
n'a pas de solution. Les priorités, leurs variantes et CBS glouton sont incomplets. Enfin,
seules des grilles aléatoires d'au plus 32×32 ont été évaluées.

## Légendes

**Figure 1.** Taux de solutions valides en fonction du nombre d'agents, pour chaque taille
de grille, toutes densités d'obstacles confondues (`results/figures/full/success_rate.pdf`).

**Figure 2.** Temps de calcul médian des exécutions réussies, en échelle logarithmique
(`results/figures/full/runtime.pdf`).

**Tableau 1.** Variantes et méthodes de base sur les 1 220 instances de l'expérience des
variantes. L'écart moyen et l'optimum atteint sont calculés sur les 837 instances dont
l'optimum est connu et que les quatre méthodes non optimales résolvent toutes.
