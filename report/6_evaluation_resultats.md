# 6.2 Résultats

Rédaction : Çağlar Fidan. Figures : `results/figures/full/`. Les nombres cités proviennent de
`results/figures/full/summary.csv` et de `results/raw/full.csv` (4 100 exécutions).

**Validité.** Aucune des 2 880 exécutions de la planification par priorités, de A* joint et
de CBS n'a produit de solution invalide. Sur les 381 instances résolues à la fois par A*
joint et par CBS, les deux méthodes trouvent exactement la même somme des coûts, ce qui
confirme expérimentalement leur optimalité. Les échecs de A* joint et de CBS sont tous dus
à la limite de 60 secondes ; ceux de la planification par priorités surviennent en
moins de 0,2 seconde, lorsqu'un agent ne trouve plus de chemin compatible avec les
réservations des agents plus prioritaires.

**Passage à l'échelle (figure success_rate).** A* indépendant ignore les autres agents :
ses chemins ne sont valides que dans 83 % des cas avec deux agents, et dans 8 % des cas
avec huit agents. Le nombre de conflits qu'il laisse croît ensuite rapidement avec le
nombre d'agents. A* joint est la méthode qui passe le moins bien à l'échelle : elle ne
résout plus la moitié des instances au-delà de 3 à 10 agents selon la grille. Chaque
développement d'un état joint génère jusqu'à 5^k successeurs ; la médiane observée passe de
5 successeurs par nœud développé avec deux agents à près de 80 000 avec dix agents. En
mémoire, une exécution interrompue par la limite de temps occupe en médiane 2 Go, jusqu'à
4 Go. CBS résout au moins la moitié des instances jusqu'à 14 agents sur la grille 8×8 et
jusqu'à 30 agents sur la grille 32×32 avec 10 % d'obstacles. La planification par
priorités est la plus robuste sur les grandes grilles : sur 32×32, elle résout au moins
60 % des instances avec 30 agents, quelle que soit la densité.

**Influence de la taille et de la densité.** Pour une même densité, les grilles petites
sont les plus difficiles pour les méthodes découplées, car les agents s'y croisent plus
souvent. A* joint suit la tendance inverse : sa difficulté dépend surtout de la longueur
des chemins, qui augmente la profondeur de la recherche. Ainsi, son facteur de
branchement effectif b\* diminue avec la taille de la grille, de 2 à 4 sur 8×8 à environ
1,2 à 1,7 sur 32×32, mais la profondeur plus grande compense cette baisse. Une densité
d'obstacles plus élevée crée des couloirs et réduit nettement le nombre d'agents traités
par CBS : sur 16×16, la limite des 50 % de réussite passe de 20 agents avec 10 %
d'obstacles à 12 agents avec 30 %.

**Qualité des solutions (figure cost_gap).** Sur les 828 instances résolues à la fois
par CBS et par la planification par priorités, cette dernière n'est jamais meilleure que
l'optimum. Elle l'atteint dans 56 % des cas, avec un écart moyen de 2,8 % et un écart
maximal de 39 %. L'écart moyen diminue avec la taille de la grille : 5,0 % sur 8×8, 2,8 %
sur 16×16 et 1,4 % sur 32×32. Pour les grands nombres d'agents, CBS échoue souvent et
l'écart est alors mesuré par rapport à la borne inférieure : les valeurs élevées à droite
de la figure surestiment l'écart réel.

**Temps de calcul (figure runtime).** A* indépendant et la planification par
priorités restent sous 100 ms en médiane dans toutes les configurations. Le temps de CBS
augmente de plusieurs ordres de grandeur avec le nombre d'agents, puis semble diminuer
pour les plus grands nombres d'agents. Cette baisse est un effet de sélection : seules les
instances faciles sont encore résolues, comme nous l'avons indiqué dans le protocole.

**Synthèse.** Aucune méthode ne domine : A* joint garantit l'optimalité mais ne traite
qu'une poignée d'agents ; CBS conserve l'optimalité bien plus loin tant que les conflits
restent peu nombreux ; la planification par priorités est rapide et presque optimale sur
les grandes grilles peu encombrées, mais incomplète : elle échoue sur 38 instances que
CBS résout. À l'inverse, elle résout 146 instances sur lesquelles CBS dépasse la limite de
temps. Enfin, CBS ne peut pas prouver qu'une instance n'a pas de solution : sur une
instance insoluble, il cherche jusqu'à la limite de temps.
