# Deneyler: rapor ve sunum için rehber

Hazırlayan: Çağlar Fidan (D rolü, deneyler ve değerlendirme). Son güncelleme: 8 Aralık 2026.

Bu dosya, raporu Overleaf'te birleştiren Kayra ve sunumu birlikte hazırlayan ekip için
yazıldı. Raporun 6. bölümü son halinde; sunumdaki deney sonuçları kısmını ben anlatacağım,
slayt içeriği ve konuşma metni aşağıda. Buradaki her sayı ham sonuçlardan hesaplandı ve
kontrol edildi. Bir sayı değişecekse lütfen önce bana sorun.

## 1. Durum

| İş | Durum |
|---|---|
| 6. bölümün son hali, bellek ve makespan eki ile türevlerin sonuçları dahil | Tamam: `report/6_evaluation.md` |
| Rapora girecek şekiller ve tablo | Seçildi, aşağıda |
| Sunumdaki deney sonuçları kısmı | Slaytlar ve konuşma metni aşağıda; konuşmayı ben yapacağım |
| Deney kısmının yapay zekâ kullanım beyanı | Önerilen metin 8. bölümde |

`6_complement_memoire_makespan.md` ve `variantes.md` dosyasının “Pour la section 6” kısmı
6. bölümün içine alındı; Overleaf'e ayrıca aktarılmalarına gerek yok. `variantes.md`
dosyasının “Pour la section 4” kısmı Ahmet'in bölümüne aittir.

## 2. Dosyalar

| Dosya | İçerik |
|---|---|
| `report/6_evaluation.md` | Raporun 6. bölümü, Fransızca, son hali. Doğrudan Overleaf'e aktarılır. |
| `results/figures/full/success_rate.pdf` | Şekil 1. |
| `results/figures/full/runtime.pdf` | Şekil 2. |
| `results/figures/full/*.png`, `results/figures/variants/*.png` | Sunum için şekiller. |
| `results/raw/full.csv` | Ana deney: 4 yöntem, 4.100 çalıştırma. |
| `results/raw/variants.csv` | Türev deneyi: 6 yöntem, 7.040 çalıştırma, Önder'in bilgisayarında. |
| `report/6_evaluation_protocole.md`, `report/6_evaluation_resultats.md` | Uzun taslaklar; yalnızca ayrıntı gerekirse. |
| `DECISIONS.md`, “Deneyler” bölümü | Deney kararları ve gerekçeleri; soru-cevap için kaynak. |

## 3. Overleaf'e aktarırken

- **Uzunluk.** Metin tablo dahil yaklaşık 670 kelime; iki şekille birlikte yaklaşık 1,5 sayfa.
- **Rapora girmeyenler.** Dosyanın başındaki “Rédaction” paragrafı rapora girmez. “Légendes”
  başlığının altındaki metinler şekillerin ve tablonun altına taşınır.
- **Şekiller.** İki şekil de geniştir, sayfa genişliğinde kullanılmalı.
- **Tablo.** “Tableau 1”, “Variantes” paragrafından hemen sonra gelir.
- **Yer yetmezse,** şu sırayla kısaltılabilir; sonuçların ana fikri bozulmaz:
  1. “Mémoire” paragrafı tek cümleye iner: “A\* joint atteint jusqu'à 3,9 Go de mémoire,
     contre moins de 20 Mo pour les méthodes fondées sur les priorités.”
  2. “Qualité” paragrafındaki makespan cümlesi çıkarılır.
  3. Şekil 2 çıkarılır ve metindeki “(figures 1 et 2)” ifadesi “(figure 1)” olur.
- **Terimler.** Ahmet'in 4. ve Önder'in 5. bölümüyle aynı: A\* indépendant, A\* joint,
  planification par priorités, CBS, priorités avec redémarrages, LNS, CBS glouton, CBS à
  heuristique exacte, somme des coûts.

## 4. Ana sonuçlar

Her yöntemin örneklerin en az yarısını çözebildiği en büyük ajan sayısı, ana deney. Her
hücrede üç engel oranı sırasıyla: %10 / %20 / %30.

| Yöntem | 8×8 | 16×16 | 32×32 |
|---|---|---|---|
| A\* indépendant | 3 / 4 / 3 | 6 / 4 / 5 | 6 / 5 / 4 |
| A\* joint | 10 / 6 / 6 | 6 / 6 / 5 | 5 / 5 / 3 |
| Planification par priorités | 18 / 12 / 8 | 30 / 30 / 20 | 30 / 30 / 30 |
| CBS | 14 / 12 / 8 | 20 / 18 / 12 | 30 / 25 / 14 |

Akılda tutulacak sayılar:

- Koordinasyonlu yöntemlerin 9.920 çalıştırmasında tek bir geçersiz çözüm yok.
- A\* joint ve CBS, ikisinin de çözdüğü 381 örneğin hepsinde aynı optimal maliyeti buldu.
- A\* indépendant iki ajanda örneklerin %83'ünde, sekiz ajanda yalnızca %8'inde geçerli.
- Öncelikli planlama optimumu %56 oranında buluyor; ortalama fark %2,8, en kötü durumda %39.
- On ajanda A\* joint'te bir düğüm açmak medyan olarak yaklaşık 80.000 komşu üretiyor.
- Türevler: yeniden başlatma öncelikli planlamanın 204 başarısızlığının 148'ini kurtarıyor;
  LNS optimumu %92 oranında, medyan 5 ms'de buluyor; CBS glouton, CBS'nin süresinin
  yetmediği 229 örneğin 215'ini çözüyor; gerçek mesafe heuristiği açılan düğümleri %35
  azaltıyor ama çözülen örnek sayısını değiştirmiyor.
- Bellek: öncelikli planlama ve türevleri 20 MB'ın altında, CBS ve türevleri en fazla 2,2 GB,
  A\* joint en fazla 3,9 GB.

## 5. Yanlış okunmaması gerekenler

- **İki deneyin sayıları karıştırılmamalı.** Ana deney ile türev deneyi farklı bilgisayarlarda
  çalıştı. CBS ana deneyde 866, türev deneyinde 871 örnek çözüyor: ikinci bilgisayar yaklaşık
  %10 daha hızlı ve fazladan çözülen beş örneğin hepsi 54–60 saniyede, yani sınıra çok yakın.
  Ortak çözülen örneklerde maliyet ve düğüm sayıları birebir aynı.
- **Süre ve düğüm şekilleri yalnızca çözülen örnekleri gösteriyor.** CBS'nin süresi çok ajanda
  düşüyor gibi görünür; nedeni, o noktada yalnızca kolay örnekleri çözebilmesidir.
- **A\* joint'te açılan düğüm sayısı küçük görünür.** Maliyet üretilen düğümlerde ortaya çıkar;
  `expanded_nodes.pdf` bu yüzden rapora önerilmedi.
- **Maliyet farkı şeklinin sağ tarafı abartılıdır.** CBS'nin çözemediği örneklerde fark alt
  sınıra göre ölçülür. Metindeki %2,8 ve %39 yalnızca CBS'nin optimumuna göre hesaplandı.
- **A\* indépendant için “başarı” geçerli çözüm demektir.** Yollar her zaman döner ama
  çakışabilir; yalnızca çakışmasız olanlar sayıldı.

## 6. Sunum: deney sonuçları, yaklaşık 2,5 dakika

Üç slayt. Konuşma metni Fransızca, toplam yaklaşık 2,5 dakika.

**Slayt 1: Protocole (yaklaşık 30 saniye).** Madde olarak: 8×8, 16×16, 32×32; %10–30 engel;
2–30 ajan; her durumda 10 örnek; 60 s sınır; 4.100 + 7.040 çalıştırma; bağımsız doğrulayıcı.

> Pour comparer les méthodes, nous avons généré des instances aléatoires à partir de graines
> fixées : des grilles de 8 sur 8 à 32 sur 32, avec 10 à 30 % d'obstacles et de 2 à 30
> agents. Toutes les méthodes sont testées sur les mêmes instances, avec 60 secondes par
> exécution, et chaque solution est vérifiée par un validateur indépendant. Sur plus de
> 11 000 exécutions, aucune méthode coordonnée n'a produit de solution invalide.

**Slayt 2: Résultats (yaklaşık 1 dakika).** Şekil: `full/success_rate.png`. Altına tek satır:
“A\* joint = CBS sur 381 instances · priorités : +2,8 % en moyenne”.

> Ce graphique montre le taux de réussite en fonction du nombre d'agents. A\* indépendant, en
> bleu, échoue presque toujours dès huit agents, car il ignore les autres. A\* joint, en
> orange, est optimal mais s'arrête entre 3 et 10 agents : avec dix agents, chaque nœud
> développé produit près de 80 000 successeurs. CBS, en jaune, trouve le même optimum et va
> beaucoup plus loin, jusqu'à 30 agents sur la grande grille. La planification par priorités,
> en vert, est la plus rapide des méthodes coordonnées et la plus robuste sur les grandes
> grilles, et son coût ne dépasse l'optimum que de 2,8 % en moyenne.

**Slayt 3: Variantes et limites (yaklaşık 1 dakika).** Sol tarafta 6. bölümdeki tablo,
sağda üç madde: priorités incomplètes; CBS ne prouve pas l'absence de solution; grilles
aléatoires seulement.

> Les variantes montrent qu'un seul changement déplace le compromis. Avec plusieurs ordres de
> priorité, nous récupérons près des trois quarts des échecs, et LNS atteint l'optimum dans 92 %
> des cas en quelques millisecondes. CBS glouton résout presque toutes les instances où CBS
> dépasse la limite, mais n'est plus optimal. L'heuristique exacte, elle, n'aide presque pas
> CBS : son coût vient de l'arbre de contraintes. Nos résultats ont aussi des limites : les
> méthodes fondées sur les priorités sont incomplètes, CBS ne peut pas prouver qu'une instance
> n'a pas de solution, et nous n'avons testé que des grilles aléatoires.

Renkler bütün şekillerde aynı: A\* indépendant mavi daire, A\* joint turuncu kare,
planification par priorités yeşil üçgen, CBS sarı elmas. Slaytlarda bu renkler korunmalı.

## 7. Olası sorular ve cevaplar

**Comment savez-vous que vos solutions sont correctes ?**
Chaque solution passe par un validateur indépendant des algorithmes, qui vérifie les
déplacements et l'absence de conflits de sommet et d'arête. De plus, A\* joint et CBS, deux
méthodes optimales implémentées différemment, trouvent le même coût sur 381 instances.

**Pourquoi utiliser la médiane et non la moyenne ?**
Quelques instances très difficiles suffisent à déformer une moyenne. La médiane décrit le
comportement typique ; elle est toujours lue avec le taux de réussite.

**Pourquoi le temps de CBS diminue-t-il pour beaucoup d'agents ?**
La médiane ne porte que sur les instances résolues. Avec beaucoup d'agents, CBS ne résout
plus que les instances faciles, d'où cette baisse apparente.

**Pourquoi A\* joint développe-t-il si peu de nœuds ?**
Développer un état joint revient à générer toutes les combinaisons de mouvements des agents :
avec dix agents, près de 80 000 successeurs par nœud. Le coût apparaît dans les nœuds
générés, et c'est sur eux que nous calculons le facteur de branchement effectif.

**La planification par priorités peut-elle faire mieux que CBS ?**
Jamais sur la somme des coûts, que CBS minimise. Sur l'instant d'arrivée du dernier agent,
elle fait parfois mieux, parce que CBS n'optimise pas ce critère.

**Pourquoi deux expériences séparées ?**
Les variantes ont été ajoutées après l'expérience principale et lancées sur une autre
machine. Comme les temps dépendent de la machine, leurs méthodes de base y ont été relancées :
chaque variante est comparée à sa base dans les mêmes conditions.

**Pourquoi CBS résout-il 866 instances dans une expérience et 871 dans l'autre ?**
La seconde machine est environ 10 % plus rapide, et les cinq instances supplémentaires sont
résolues entre 54 et 60 secondes, juste sous la limite. Sur les instances communes, les
coûts et les nombres de nœuds sont identiques.

**Pourquoi l'heuristique exacte n'aide-t-elle pas davantage CBS ?**
Elle réduit de 35 % les nœuds du niveau bas, mais la difficulté de CBS vient du nombre de
nœuds de l'arbre de contraintes, que l'heuristique ne change pas.

**CBS glouton est-il complet ?**
Non. En triant par nombre de conflits, il peut s'enfoncer indéfiniment dans une branche ; il
dépasse la limite sur 58 instances et perd la garantie d'optimalité.

**Pourquoi arrêter une méthode après un échec complet ?**
C'est la règle annoncée dans notre plan : on augmente le nombre d'agents jusqu'à ce que la
méthode échoue. Les valeurs non testées comptent comme des échecs ; aucune méthode n'est
donc avantagée.

**Que fait CBS sur une instance sans solution ?**
Il ne peut pas le prouver et continue à chercher jusqu'à la limite de temps. A\* joint, lui,
peut le prouver, mais seulement pour de très petits problèmes.

**Les résultats sont-ils reproductibles ?**
Oui. Les instances sont générées à partir de graines fixées, et les paramètres, la version
du code et la machine sont enregistrés avec les résultats. Une seule commande relance
chaque expérience, une autre régénère les figures.

## 8. Yapay zekâ kullanımı, deney kısmı

Şartname kullanılan yapay zekâ araçlarının belgelenmesini istiyor. Deney kısmı için önerilen
metin; Önder'in arayüz ve türevler için önerdiği cümle `variantes.md` dosyasının sonunda:

> Pour la partie expérimentale, le générateur d'instances, le validateur, les scripts
> d'expérience et les figures ont été développés avec l'aide de l'assistant Claude
> (Anthropic). Nous avons vérifié les résultats de plusieurs façons : chaque solution est
> contrôlée par le validateur, les coûts de A\* joint et de CBS ont été comparés entre eux,
> chaque figure a été relue, et chaque nombre cité dans ce rapport a été recalculé à partir
> des données brutes.

## 9. Sayıları yeniden üretmek

Depo klasöründe:

```sh
python -m experiments.plots results/raw/full.csv       # ana deneyin şekilleri, birkaç saniye
python -m experiments.plots results/raw/variants.csv   # türev deneyinin şekilleri
python -m experiments.run --config full --workers 6    # ana deney, yaklaşık 3,5 saat
python -m experiments.run --config variants --workers 6
```

Şekilleri yeniden üretmek için deneyleri tekrar çalıştırmak gerekmez; `plots` komutları
yeterli.
