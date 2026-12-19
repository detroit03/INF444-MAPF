# INF444 – Planification de chemins multi-agents

Galatasaray Üniversitesi INF444 Yapay Zekâ dersi projesi, Güz 2026-2027.

Ekip: Çağlar Fidan, Ahmet Metin, Gökay Kayra Bereket, Önder Akyüz

Engelli bir ızgara üzerinde birden fazla ajanın çarpışmadan hedeflerine ulaşması problemi
için dört arama yöntemi karşılaştırılıyor: bağımsız A*, ortak durum uzayında A*,
öncelikli planlama ve Conflict-Based Search. Bunlara, her biri tek bir şeyi değiştiren dört
türev eklendi: yeniden başlatmalı öncelikli planlama, yerel arama (LNS), greedy CBS ve
BFS heuristikli CBS.

## Kurulum

Python 3.11 veya üstü gerekir.

```sh
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Kullanım

```sh
python -m mapf instances/corridor.txt --paths     # bir örneği çöz ve doğrula
python -m viz instances/corridor.txt              # çözümü pencerede oynat
python -m mapf.generator --size 16 16 --density 0.2 --agents 6 --seed 1 -o instances/ornek.txt
pytest                                             # testleri çalıştır
```

## Arayüz

`python -m viz <örnek>` örneği seçili yöntemle çözer ve pencerede oynatır. `-a` yöntemi,
`-t` süre sınırını (varsayılan 10 s), `-s` hızı (saniyede adım) seçer.

| Tuş | Ne yapar |
|---|---|
| boşluk, sağ/sol ok | oynat/durdur, bir adım ileri/geri (Shift ile 10) |
| R veya Home, End | başa dön, sona git |
| P | ajanların kalan yollarını göster/gizle |
| yukarı/aşağı ok | hızı iki katına çıkar/yarıya indir |
| 1-8, panelde tıklama | yöntemi seç ve yeniden çöz |
| - ve + (ya da =, *, tuş takımı) | süre sınırını değiştir; Türkçe Q klavyede de çalışır |
| E | harita editörü; tekrar E haritayı çözer |
| T | arama izi modu; tekrar T çözüme döner |
| V | arama modunda CBS kısıt ağacını göster/gizle |
| C | bütün yöntemleri karşılaştır; C veya Esc tabloyu kapatır |
| F1, F2, F3, F4 | `instances/demo_1_*`, ..., `demo_4_*` demo örneğini aç |
| Q, Esc | çık |

Ajanlar iki adım arasında kayarak ilerler; çakışma, ajanların buluştuğu anda kırmızı ve
hafif nabız gibi atarak gösterilir, kenar çakışması yer değiştirme sürerken görünür. Aynı
hücredeki ajanlar yan yana çizilir, hedefler ajan renginde bayraktır. Yüksek DPI (Retina)
ekranlarda pencere tam çözünürlükte çizilir. Yazı tipi IBM Plex Sans'tır
(`viz/assets/`, SIL Open Font License, `OFL.txt`). Sağdaki panel `ALGORITHMS` sözlüğündeki
yöntemleri listeler (yeni eklenen yöntem kendiliğinden görünür) ve son çözümün başarısını,
geçerliliğini, SOC, makespan, açılan düğüm, süre, çakışma sayısı ve süre sınırına takılıp
takılmadığını gösterir. Çözüm ve karşılaştırma arka planda çalışır, pencere donmaz.

Editörde sol tık engel koyar/kaldırır, S ve G farenin altındaki hücreye başlangıç ve hedef
koyar (ajanlar konma sırasıyla numaralanır), sağ tık (ya da Ctrl+sol tık) o hücredeki başlangıç ve hedefi siler.
N `mapf.generator` ile rastgele harita üretir (`yükseklik genişlik yoğunluk ajan tohum`),
O `instances/` altından dosya açar, Ctrl+S (Mac'te Cmd+S de) oraya kaydeder. Hatalar altta kısa bir uyarı verir.

Arama modunda her `expand` olayının hücresi, açan ajanın açık renginde boyanır (ortak A*'ta
bütün ajanların hücreleri); panelde son açılan hücrenin g, h, f değerleri ve olay listesi görünür.
Liste olayları kısa satırlarla yazar: CBS'de `constraint a1 (1,3) t=3` ve `node 12: cost 27, 2 conflicts`,
yeniden başlatmalı öncelikli planlamada `order 2 0 1 3: cost 29`, LNS'te `replan 4 0 3 1: cost 35`.
Kenar kısıtında `cell` ve `to` hücreleri birlikte çerçevelenir. Geri sarma olayları tek tek geri alır. Karşılaştırma tablosundaki süreler yalnızca fikir
vermek içindir; rapordaki ölçümler `experiments.run` ile alınır.

V tuşu, izde `cbs_node` olayı varsa (cbs, greedy_cbs, cbs_bfs) ızgara ile panel arasında CBS
kısıt ağacını açar; pencere bunun için genişler, tekrar V ağacı kapatır. Ağaç o ana kadarki
olaylarla kurulur, geri sarınca küçülür: kök üstte, her düğümde maliyeti yazar, o an açılan
düğüm mavi çerçeveli, çakışmasız (çözüm) düğüm yeşildir. Her kenar kısıtı alan ajanın
rengindedir ve `a1 (1,3) t=3` gibi bir etiket taşır; ağaç sıklaşınca yalnızca o anki düğüme
inen daldaki etiketler kalır, yüzlerce düğümde düğümler noktaya küçülür.

### Demo senaryoları

- `demo_1_crossing.txt` (F1): dört ajan bir kavşaktan karşıya geçer; bağımsız A* ile hepsi t=3'te merkezde çakışır, diğer yöntemler SOC 29 ile çözer.
- `demo_2_corridor.txt` (F2): `corridor.txt` koridoru; öncelikli planlama çözüm bulamaz, ortak A* ve CBS cep hücresini kullanarak SOC 15 ile çözer.
- `demo_3_cbs.txt` (F3): 8x8, 5 ajan (tohum 19); öncelikli planlama SOC 39, CBS optimal SOC 35'i hemen, ortak A* aynı sonucu 2-3 saniyede bulur.
- `demo_4_warehouse.txt` (F4): 7x13 depo haritası, 8 ajan. Öncelikli planlama SOC 79, yeniden başlatmalı hali 73, greedy CBS 69; LNS, CBS ve BFS heuristikli CBS optimum 66'yı bulur, ortak A* süre sınırına takılır. Yedi yöntemin farkı C tablosunda tek ekranda görülür.

Sunumda canlı demo çalışmazsa `presentation/backup_demo.mp4` oynatılır: dört demo, arama modu, kısıt
ağacı, karşılaştırma tablosu ve deney şekilleri, Fransızca açıklamalarla, yaklaşık iki buçuk
dakika.

### Trace formatı

Arayüz `Result.trace` listesini okur; olaylar `mapf.search.SearchStats.log` ile kaydedilir:

```python
stats.log("expand", agent=0, cell=(r, c), g=3, h=4)       # tek ajanlı arama
stats.log("expand", cells=[(r0, c0), (r1, c1)], g=3, h=4)  # ortak A*: cells[i] ajan i'nin hücresi
stats.log("constraint", agent=1, cell=(r, c), time=3)     # CBS köşe kısıtı
stats.log("constraint", agent=1, cell=(r, c), to=(r2, c2), time=3)  # CBS kenar kısıtı
stats.log("cbs_node", id=0, cost=12, conflicts=1)         # CBS kök düğümü
stats.log("cbs_node", id=2, cost=13, conflicts=1,         # diğer düğümler: üst düğüm ve
          parent=0, agent=1, cell=(r, c), time=3)         # düğümü oluşturan kısıt (kenarda to da)
stats.log("restart", attempt=1, order=[1, 0], cost=8)     # denenen öncelik sırası; çözüm yoksa cost=None
stats.log("lns_round", round=1, agents=[4, 0], cost=35)   # LNS turu; 0. turda agents yok
```

`expand` hücreleri boyar; `constraint`, `cbs_node`, `restart` ve `lns_round` paneldeki listeye
girer, `cbs_node` olayları ayrıca kısıt ağacını kurar. Başka olaylar yalnızca o anki olay
olarak `ad=değer` biçiminde gösterilir.

## Deneyler

```sh
python -m experiments.run --config pilot                 # kısa ön deney
python -m experiments.run --config full --workers 6      # projedeki tam deney
python -m experiments.run --config full --workers 6 --resume   # yarıda kalan deneye devam
python -m experiments.run --config variants --workers 6 # sonradan eklenen yöntemler
```

`variants` ayarı, tam deneyle aynı örneklerde dört türev yöntemi ve türedikleri iki yöntemi
(öncelikli planlama ve CBS) çalıştırır. Böylece her türev, kendi referansıyla aynı
bilgisayarda ölçülür; sonuçlar `results/raw/variants.csv`, şekiller
`results/figures/variants/` altındadır.

Deney bilgisayar kapanır ya da süreç durursa `--resume` ile kaldığı yerden sürer: tamamlanmış
adımlar korunur, yarım kalan adım ve yarım satırlar atılıp yeniden çalıştırılır. Farklı
ayarlarla üretilmiş sonuçlara devam edilmez; her devam `.json` dosyasına kaydedilir.

Ayarlar `experiments/configs.py` dosyasında. Her çalıştırma `results/raw/` altına bir CSV
ve aynı adla, ayarları, commit'i ve makineyi kaydeden bir `.json` dosyası yazar. Bir
yöntem belirli bir ajan sayısında bütün örneklerde başarısız olursa, o yöntem için daha
fazla ajan denenmez. Ortak A* 60 saniyede birkaç gigabayt belleğe ulaşabildiği için tam
deneyde aynı anda en fazla iki ortak A* çalıştırması yapılır (`worker_limits`). Tam deney
plandaki dört yöntemle sınırlıdır; yöntem listesi boş bırakılan bir ayar (`pilot`)
`ALGORITHMS` sözlüğündeki bütün yöntemleri çalıştırır.

Rapor için şekiller ve özet tablo tek komutla üretilir:

```sh
python -m experiments.plots results/raw/full.csv
python -m experiments.plots results/raw/variants.csv
```

Çıktılar `results/figures/<ayar>/` altına yazılır: her şekil rapor için PDF, sunum için
PNG olarak, yanında `summary.csv`. Şekiller: başarı oranı (toplam ve her engel oranı
için ayrı), süre, açılan düğüm, optimuma göre maliyet farkı, ortak A* için etkin
dallanma faktörü ve bağımsız A*'ın bıraktığı çakışmalar. Hesaplama kuralları
`experiments/analysis.py` dosyasının başında yazılıdır.

CSV sütunları: `success` her ajana süre sınırı içinde bir yol bulunduğunu, `valid` ise
yolların doğrulayıcıdan geçtiğini gösterir. `soc_lower_bound`, ajanların tek tek en kısa
yollarının toplamıdır ve optimal maliyetin alt sınırıdır. `peak_memory`, çalıştırma
sırasında sürecin bellek tepe değerindeki artıştır, bayt cinsinden.

## Proje yapısı

```
mapf/
  grid.py          ızgara, komşuluk, Manhattan mesafesi, BFS ile gerçek mesafe
  instance.py      problem örneği ve dosya formatı
  result.py        tüm algoritmaların ortak çıktısı: Result, SOC, makespan
  search.py        sayaçlar, süre sınırı, arama izi
  generator.py     tohumlu rastgele örnek üretici
  validate.py      çözüm doğrulayıcı: yol hataları, köşe ve kenar çakışmaları
  algorithms/
    __init__.py    ALGORITHMS sözlüğü: arayüz ve deneyler algoritmaları buradan seçer
    astar.py       tek ajanlı A*
    independent.py bağımsız A*
    spacetime.py   köşe ve kenar kısıtlı uzay-zaman A*
    prioritized.py öncelikli planlama ve yeniden başlatmalı hali
    lns.py         yerel arama: Large Neighbourhood Search
    joint_astar.py ortak durum uzayında A*
    cbs.py         Conflict-Based Search, greedy ve BFS heuristikli halleri
viz/
  player.py        çözümün adım adım oynatılması
  trace_player.py  arama izinin oynatılması ve geri sarılması
  tree.py          CBS kısıt ağacının yerleşimi
  editor.py        harita editörü
  panel.py         yöntem seçimi, süre sınırı, son çözümün özeti
  comparison.py    bütün yöntemlerin karşılaştırma tablosu
  draw.py          çizim (pygame), yüksek DPI ölçeği Canvas sınıfında
  assets/          yazı tipi ve lisansı
  app.py           modlar, tuşlar, arka plan işçisi ve ana döngü (pygame)
experiments/
  configs.py       deney ayarları: pilot, full ve variants
  run.py           deney koşucusu
  metrics.py       etkin dallanma faktörü
  analysis.py      ham sonuçlardan özet istatistikler
  plots.py         rapor şekilleri ve özet tablo
instances/         örnek dosyaları
report/            raporun bölüm taslakları (Fransızca, teslim paketine girmez)
presentation/      sunum için yedek demo videosu
DECISIONS.md       projede verilen kararlar ve gerekçeleri
tests/
```

Her algoritma aynı imzaya sahiptir ve `ALGORITHMS` sözlüğüne eklenir:

```python
solve(instance, time_limit=60.0, record_trace=False) -> Result
```

`Result` alanları: `paths`, `success`, `soc`, `makespan`, `expanded`, `generated`,
`runtime`, `peak_memory`, `timed_out`, `trace`. Bir yol, ajanın t = 0, 1, 2, ...
anlarındaki hücrelerinin listesidir; yol bittikten sonra ajan son hücresinde kalır.
`success`, her ajana süre sınırı içinde bir yol bulunduğunu gösterir, yolların
çakışmasız olduğunu göstermez.

## Çalışma düzeni

Kurulumdan Pull Request'e kadar tüm adımlar [CONTRIBUTING.md](CONTRIBUTING.md)
dosyasında anlatılıyor. Özetle:

- `main` dalı her zaman çalışır durumda tutulur, doğrudan `main` üzerine commit atılmaz.
- Her iş ayrı bir dalda yapılır: `git switch -c ahmet/cbs`
- İş bitince Pull Request açılır ve birleştirilir; kod ancak o zaman `main`'de görünür.
- Birleştirmeden önce testlerin geçtiği kontrol edilir: `pytest`
