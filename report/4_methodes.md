# 4. Méthodes d'IA

Rédaction : Ahmet Metin. Brouillon à relire ; budget : 1 page.

Les quatre approches reposent sur la recherche A\* dans un espace d'états, avec la distance
de Manhattan comme heuristique. Sur une grille 4-connexe à coût unitaire, cette distance ne
surestime jamais le nombre réel de pas et respecte h(n) ≤ c(n, a, n') + h(n'). Elle est donc
admissible et cohérente, ce qui garantit qu'un nœud déjà développé n'a jamais besoin d'être
rouvert.

**A\* indépendant (référence).** Chaque agent calcule son plus court chemin séparément, sans
prendre en compte les autres. Les chemins obtenus sont optimaux individuellement et leur somme
des coûts donne une borne inférieure de l'optimum global, mais des collisions peuvent apparaître.
Cette méthode sert uniquement de point de comparaison pour montrer l'intérêt de la coordination.

**A\* espace-temps.** Les trois méthodes coordonnées utilisent une variante d'A\* où chaque état
est un couple (case, t). Attendre sur place coûte 1 comme un déplacement, donc g correspond
directement au temps écoulé. La recherche gère des contraintes de sommet (ne pas occuper la case
v à l'instant t) et d'arête (ne pas traverser de u vers v entre t et t + 1). Pour s'arrêter sur
son but, l'agent doit aussi vérifier qu'aucune contrainte future ne l'obligera à repartir. Comme
le temps peut croître sans limite, l'espace d'états serait infini ; après la dernière contrainte,
les conditions ne changent plus, donc tous les états d'une même case à partir de cet instant sont
regroupés. L'espace redevient fini et l'algorithme termine même si aucun chemin n'existe.

**A\* joint.** Tous les agents avancent en même temps dans un état commun qui regroupe leurs
positions actuelles et indique, pour chacun, s'il a définitivement atteint son but. Avec au plus
5 actions par agent, le facteur de branchement peut atteindre 5^k avant filtrage des conflits, et
l'espace d'états compte jusqu'à |V|^k · 2^k états. Un agent terminé ne paie plus rien ; un agent
qui passe ou attend sur son but sans être terminé paie 1 par pas, ce qui fait correspondre g à la
somme des coûts. L'heuristique additionne les distances de Manhattan des agents non terminés (ou
2 si l'agent est déjà sur son but, car il devra en sortir puis revenir). La méthode est complète
et optimale, mais son coût explose exponentiellement avec k.

**Planification par priorités.** Les agents sont planifiés un par un dans l'ordre de leur indice.
Une fois le chemin d'un agent trouvé, ses positions et transitions deviennent des contraintes
pour les agents suivants, et sa case finale reste bloquée indéfiniment. On n'effectue que k
recherches espace-temps, ce qui rend la méthode très rapide. En contrepartie, un agent déjà
planifié ne laisse jamais passer les suivants : l'algorithme n'est ni complet ni optimal, et le
résultat dépend de l'ordre choisi.

**Conflict-Based Search (CBS).** CBS fonctionne à deux niveaux. Au niveau haut, une recherche
meilleur-d'abord parcourt un arbre de contraintes trié par somme des coûts (puis par nombre de
conflits en cas d'égalité). Lorsqu'un nœud contient un conflit, il est divisé en deux fils,
chacun ajoutant une contrainte à l'un des deux agents impliqués. Au niveau bas, seul l'agent qui
reçoit la nouvelle contrainte est replanifié avec A\* espace-temps. Comme toute solution valide
reste présente dans au moins un des deux fils et que le coût ne peut pas diminuer en descendant
dans l'arbre, le premier nœud sans conflit extrait est optimal. La complexité dépend surtout du
nombre de conflits plutôt que de k. En revanche, si l'instance n'a pas de solution, l'arbre peut
grandir indéfiniment et seule la limite de temps arrête l'exécution.

| Méthode | Complète | Optimale | Taille de la recherche |
|---|---|---|---|
| A\* indépendant | sans objet (conflits) | non | k recherches sur la grille |
| Priorités | non | non | k recherches espace-temps |
| A\* joint | oui | oui | jusqu'à \|V\|^k · 2^k états |
| CBS | oui (si une solution existe) | oui | exponentielle en nombre de conflits |
