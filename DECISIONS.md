# Karar günlüğü

Projede verilen önemli kararlar, gerekçeleriyle birlikte burada tutulur. Raporda
seçimlerimizi gerekçelendirirken ve sunumdaki sorulara cevap verirken kaynak olarak
kullanılır. Her üye kendi alanındaki kararları ekler; yeni kayıt en alta yazılır.

Biçim: tarih, alan, karar, gerekçe, kararı veren.

## Ortak temel

**30.11.2026 · Model · Dört komşulu ızgara, birim maliyet, ayrık zaman.**
Teslim edilen planın sadeleştirilmiş versiyonu. Problemin asıl zorluğu olan ajanlar
arası bağımlılığı korurken uygulamayı ve doğrulamayı basit tutar. *Çağlar*

**30.11.2026 · Model · Yolunu bitiren ajan son hücresinde kalır; bekleme maliyeti
yalnızca ajan hedefine kalıcı olarak varana kadar sayılır.**
MAPF literatüründeki maliyetler toplamı tanımıyla aynıdır. `path_cost` bu tanımı uygular.
*Çağlar*

**30.11.2026 · Arayüz · Bütün algoritmalar `solve(instance, time_limit, record_trace)`
imzasıyla `Result` döndürür ve `ALGORITHMS` sözlüğüne kaydedilir.**
Arayüz ve deneyler yeni bir yöntemi hiçbir değişiklik yapmadan kullanabilir; üyeler
birbirini beklemeden paralel çalışabilir. *Çağlar*

**30.11.2026 · Arayüz · `Result.success` yalnızca her ajana yol bulunduğunu gösterir;
yolların geçerliliği ayrıca doğrulanır.**
Bağımsız A* her zaman yol döndürür ama yolları çakışabilir. Başarı ile geçerliliği
ayırmak, bu yöntemin kalan çakışmalarını ölçmemizi sağlar. *Çağlar*

**30.11.2026 · Heuristik · Tek ajanlı aramada Manhattan mesafesi.**
Dört komşulu ve birim maliyetli ızgarada hem kabul edilebilir hem tutarlıdır; dersteki
A* koşullarını sağlar. Rastgele 200 haritada gerçek mesafeyi hiç aşmadığı test edildi.
*Çağlar*

**30.11.2026 · Doğrulama · Bir ajanın, öndeki ajanın az önce boşalttığı hücreye girmesi
çakışma sayılmaz; hedefinde bekleyen ajana sonradan çarpılması çakışma sayılır.**
MAPF'ın standart çakışma tanımı köşe ve kenar çakışmalarıdır. Hedefte bekleyen ajan
fiziksel olarak orada durduğu için çarpışma gerçektir. *Çağlar*

## Deneyler

**30.11.2026 · Örnekler · Örnekler sabit tohumlarla üretilir; engel sayısı istenen orana,
en yakın tam sayıya yuvarlanarak, tam olarak eşittir.**
Her sonuç aynı komutla yeniden üretilebilir; dört yöntem aynı örnekler üzerinde
karşılaştırılır ve engel yoğunluğunun etkisi temiz ölçülür. *Çağlar*

**30.11.2026 · Örnekler · Başlangıç ve hedefler, haritanın en büyük bağlantılı bölgesindeki
farklı hücrelerden seçilir.**
Tek başına bile çözülemeyen örnekler deneyleri bozmaz; başarısızlık yalnızca ajanlar
arası etkileşimden kaynaklanır. *Çağlar*

**30.11.2026 · Protokol · Bir yöntem belirli bir ajan sayısında on örneğin hepsinde
başarısız olursa daha fazla ajanla denenmez; denenmeyen durumlar başarısız sayılır.**
Plandaki "yöntemler başarısız olana kadar" kuralının uygulanması. Saatlerce sürecek
zaman aşımlarını önler; hiçbir yöntem kendisine sorulmayan zor örnekler sayesinde
olduğundan iyi görünmez. *Çağlar*

**30.11.2026 · Ölçüm · Süre ve düğüm sayısında medyan kullanılır, yalnızca sonuç
döndüren çalıştırmalar üzerinden.**
Birkaç zor örnek ortalamayı bozabilir. Sınırlılığı: sık başarısız olan bir yöntemin
medyanı yalnızca kolay örnekleri yansıtır; bu yüzden her zaman başarı oranıyla birlikte
okunur ve raporda belirtilir. *Çağlar*

**30.11.2026 · Ölçüm · Maliyet farkı aynı örnekte CBS'nin optimal maliyetine göre,
CBS çözemediyse tek tek en kısa yolların toplamına göre ölçülür.**
Teslim edilen planda bu şekilde taahhüt edildi. Alt sınıra göre ölçülen fark gerçek
farktan büyük olabilir; hangi referansın kullanıldığı özet tabloda ayrıca kaydedilir.
*Çağlar*

**30.11.2026 · Ölçüm · Etkin dallanma faktörü yalnızca ortak A* için hesaplanır.**
Dersteki tanım tek bir arama ağacına ve çözüm derinliğine dayanır. Bu tanım ortak A*'a
birebir uyar; iki seviyeli CBS'de aynı sayı aynı anlamı taşımaz. *Çağlar*

**30.11.2026 · Ölçüm · Bellek, ayrı süreçte çalışan her çalıştırmanın bellek tepe
değerindeki artışla ölçülür.**
Algoritmayı yavaşlatmadan ölçer ve çalıştırmalar birbirini etkilemez. Sınırlılığı: çok
küçük aramalarda artış sıfır görünür. *Çağlar*

**03.12.2026 · Doğrulama · Dört yöntem tam deneyden önce bağımsız olarak kontrol edildi.**
600'den fazla rastgele örnekte CBS ile ortak A* 448 karşılaştırmanın hepsinde aynı
optimal maliyeti buldu; öncelikli planlama hiçbir örnekte optimumdan iyi sonuç vermedi;
geçersiz çözüm çıkmadı; süre sınırı her yöntemde çalıştı. *Çağlar*

**03.12.2026 · Deney düzeni · Tam deneyde aynı anda en fazla iki ortak A* çalıştırması.**
Ön denemede ortak A* 10 saniyede 744 MB belleğe ulaştı. 60 saniyelik sınırda birkaç
gigabayta çıkabileceği için altı paralel çalıştırma 16 GB belleği aşardı. Diğer
yöntemler altı çekirdekle çalışmaya devam eder. *Çağlar*

**03.12.2026 · Gözlem · CBS çözümü olmayan bir örnekte çözüm olmadığını kanıtlayamaz.**
Doğrulama sırasında, ortak A*'ın çözümsüz olduğunu kanıtladığı iki örnekte CBS süre
sınırına kadar aramayı sürdürdü. Raporun sınırlar kısmında belirtilecek. *Çağlar*

**03.12.2026 · Deney düzeni · Tam deneyin yedi ortak A* adımı yeniden çalıştırıldı.**
Bu adımlar (8×8, %20 engel, 10 ve 12 ajan; 8×8, %30 engel, 2–6 ajan) çalışırken aynı
bilgisayarda kısa bir test de çalıştı ve işlemciyi paylaştı. Süre ölçümlerinin temiz
olması için satırları silinip `--resume` ile tek başlarına yeniden çalıştırıldı; başarı
sayıları ilk çalıştırmayla aynı çıktı. Algoritma kodu değişmedi, yeniden çalıştırmanın
commit'i `full.json` dosyasında kayıtlı. *Çağlar*

**03.12.2026 · Kayıt · Tam deneyin ham sonuçları depoya eklendi.**
Deney yaklaşık üç buçuk saat sürüyor. `results/raw/full.csv` ve `full.json` depoda
olunca ekipteki herkes aynı sayılarla çalışır ve şekilleri tek komutla yeniden üretir.
*Çağlar*

**04.12.2026 · Deney düzeni · Türevler ayrı bir deneyde (`variants`), türedikleri iki yöntemle
birlikte ölçüldü; tam deneyin sonuçlarına dokunulmadı.**
Deney başka bir bilgisayarda çalıştı (Apple M2 Pro, 16 GB, Python 3.14.6). Süreler bilgisayara
bağlı olduğu için öncelikli planlama ve CBS aynı bilgisayarda yeniden çalıştırıldı; her türev
kendi referansıyla aynı koşulda karşılaştırılır. Örnekler, süre sınırı ve durma kuralı tam
deneyle aynı. `full` ayarı plandaki dört yönteme sabitlendi; yoksa sekiz yöntemi çalıştırır
ve `full.csv` aynı komutla üretilemezdi. *Önder*

**05.12.2026 · Doğrulama · İki referans yöntemin sonuçları iki bilgisayarda aynı çıktı.**
Öncelikli planlama 1.200 çalıştırmanın hepsinde tam deneyle aynı sonucu verdi (996 çözümde
aynı maliyet ve aynı düğüm sayısı). CBS, tam deneyde çözdüğü 866 örneğin hepsinde aynı
maliyeti ve aynı düğüm sayısını buldu. Bu bilgisayar yaklaşık %10 daha hızlı; CBS burada
beş örnek daha çözdü (871), beşi de 54–60 saniyede, yani sınıra çok yakın. Süre sınırına
yakın örneklerde başarı bilgisayara bağlıdır; raporda iki deneyin sayıları karıştırılmamalı.
*Önder*

**05.12.2026 · Deney düzeni · `variants` deneyinin CBS adımı baştan çalıştırıldı.**
Deney sırasında bilgisayarın şarjı bitti ve uykuya geçti; süreç uyanınca devam etti. CBS
çalıştırmaları tam deneydeki aynı çalıştırmalarla karşılaştırılınca, kesintiden önceki bir
noktadan sonra bilgisayarın normal hızının %25 ile %70'i arasında çalıştığı görüldü; tam
deneyde 22–44 saniyede çözülen dört örnek burada süre sınırına takıldı. CBS'nin 1.100 satırı
silindi ve bilgisayar prizdeyken, başka iş çalışmadan `--resume` ile yeniden çalıştırıldı;
hız bütün adımlarda normale döndü. Kesintiden sonra çalışan greedy CBS ve BFS
heuristikli CBS adımlarından altısı (60 çalıştırma) ayrıca yeniden ölçüldü: hiçbir sonuç
değişmedi, süre farkı %8'in altında kaldı, bu yüzden o satırlar korundu. Algoritma kodu iki
çalıştırma arasında değişmedi; devamın commit'i `variants.json` dosyasında. *Önder*

**05.12.2026 · Gözlem · BFS heuristiği CBS'nin açtığı düğümleri azaltıyor ama çözdüğü örnek
sayısını değiştirmiyor.**
İki CBS'nin birlikte çözdüğü 867 örnekte açılan düğümlerin toplamı %35 azalıyor (%10 engelde
azalma yok, %30 engelde yarı yarıya); çözülen örnek sayısı ise 871'e karşı 872. CBS'nin maliyeti
alt seviyedeki aramanın değil kısıt ağacının büyüklüğünden geliyor. Üst seviyeyi değiştiren
greedy CBS aynı örneklerde CBS'nin düğümlerinin %2'sini açıyor ve CBS'nin çözemediği 229
örneğin 215'ini çözüyor. *Önder*

## Algoritmalar

**03.12.2026 · Uzay-zaman A* · Son kısıttan sonra bir hücrenin bütün zaman adımları tek
durum sayılır.**
Zaman sınırsız olduğu için durum uzayı normalde sonsuz olur. Son kısıttan sonra haritada
yeni engel çıkmadığı için ondan sonraki zaman adımları aynı davranır. Bunları tek durumda
birleştirmek uzayı sonlu yapar ve çözüm yoksa aramanın durmasını sağlar. *Ahmet*

**03.12.2026 · Uzay-zaman A* · Hedef testi, hedefte daha sonraki bir köşe kısıtı olmadığını
da kontrol eder.**
Yoksa ajan hedefinde durur ama sonraki bir kısıt yüzünden yol geçersiz kalır. *Ahmet*

**03.12.2026 · Öncelikli planlama · Öncelik sırası ajan numarasıdır.**
Uygulaması basit ve sonuçlar tekrarlanabilir. Sıranın sonucu değiştirdiği raporda bir
örnekle gösterilir; ayrı bir sıralama sezgisi denenmedi. *Ahmet*

**03.12.2026 · Ortak A* · Durum, hücrelerin yanında her ajanın hedefine kalıcı olarak
varıp varmadığını da tutar.**
Maliyetler toplamında hedefte son bekleme bedavadır, ama ajan hedeften sonradan çıkarsa
beklediği adımlar maliyete eklenir. Bu bayrak olmadan g gerçek SOC'u vermez. Durma kararı
sadece hedefe varışta verilir; önce bekleyip sonra durmak her zaman daha pahalıdır.
Hedefinde olup henüz durmamış ajan için heuristik 2 alınır (çıkıp dönmesi gerekir). *Ahmet*

**03.12.2026 · CBS · Eşit maliyetli düğümlerde daha az çakışması olan önce açılır; her
düğümde en erken çakışma bölünür.**
Optimalliği bozmadan çözüme daha hızlı ulaşmayı sağlar. Bypass veya çakışma seçimi gibi
ek iyileştirmeler kapsam dışı bırakıldı. *Ahmet*

**03.12.2026 · CBS · `expanded` ve `generated` yalnızca alt seviye düğümlerini sayar.**
Böylece dört yöntemin sayıları aynı tür düğümü (A* düğümünü) ölçer. Kısıt ağacı düğümleri
arama izindeki `cbs_node` olaylarından takip edilir. *Ahmet*

**04.12.2026 · Kapsam · Dört yönteme, her biri tek bir şeyi değiştiren dört türev eklendi.**
İlk dört yöntemin hepsi A* ailesinden. Türevler dersteki başka kavramları aynı problemde
gösterir: greedy best-first (greedy CBS), rastgele yeniden başlatma (yeniden başlatmalı
öncelikli planlama), yerel arama (LNS) ve heuristik dominansı (BFS heuristikli CBS). Her türev
referansından tek bir noktada ayrıldığı için aradaki fark neye bağlı, açık. Mevcut dört
yöntemin davranışı değişmedi: 123 çalıştırmada yollar ve sayaçlar değişiklikten önce ve sonra
aynı çıktı; arama izindeki tek fark `cbs_node` olayına eklenen alanlar. *Önder*

**04.12.2026 · Yeniden başlatmalı öncelikli planlama · En çok 20 öncelik sırası denenir ve
en ucuz çözüm tutulur; sıra sayısı 20'yi geçmiyorsa (en çok 3 ajan) bütün sıralar denenir.**
Tam deneyin 1.200 örneğinde ölçüldü. Öncelikli planlamanın başarısız olduğu 204 örnekten
5 sıra 102'sini, 10 sıra 131'ini, 20 sıra 148'ini, 50 sıra 161'ini, 100 sıra 172'sini
çözüyor. 20'den sonra kazanç yavaşlıyor, süre ise sıra sayısıyla doğru orantılı artıyor.
Yöntem hâlâ tam değil: `corridor` örneğinde iki sıra da başarısız. *Önder*

**04.12.2026 · LNS · Tur başına 4 ajan yeniden planlanır, en çok 100 tur; komşuluk,
gecikmesiyle orantılı olasılıkla seçilen bir ajan ve rastgele üç ajandır; maliyeti
artırmayan her çözüm kabul edilir.**
CBS'nin ve öncelikli planlamanın birlikte çözdüğü 828 örnekte ölçüldü; başlangıçta optimuma
ortalama fark %2,76. 100 tur sonunda 2 ajanla %0,60, 4 ajanla %0,07, 8 ajanla %0,04 (süre
yaklaşık 1,7 kat). Ajanlar tamamen rastgele seçilirse 4 ajanla %0,21. 200 tur farkı yalnızca
%0,04'e indiriyor. Maliyet, tek tek en kısa yolların toplamına inerse arama erken durur:
çözümün optimal olduğu o anda kanıtlanmıştır. *Önder*

**04.12.2026 · LNS ve yeniden başlatma · Süre dolduğunda elde bir çözüm varsa çalıştırma
başarılı sayılır.**
İki yöntem de istenen anda durdurulabilir (anytime) ve o ana kadarki en iyi çözümü döndürür.
`timed_out` yalnızca hiç çözüm bulunamadan süre dolduğunda doğrudur. *Önder*

**04.12.2026 · Greedy CBS · Yalnızca üst seviyenin sıralaması değişir: önce çakışma sayısı,
eşitlikte maliyet.**
Alt seviye ve çakışma bölme CBS ile aynıdır. Çakışma sayısı burada bir heuristik gibi
kullanılır, maliyet garantisi kalmaz. Kısıt ağacı sonsuz olduğu için tek bir dalda süresiz
derinleşebilir; bu yüzden tamlık garantisi de yoktur. *Önder*

**04.12.2026 · Heuristik · BFS ile hesaplanan gerçek mesafe ayrı bir yöntem (`cbs_bfs`)
olarak eklendi; mevcut yöntemlerin heuristiği Manhattan kaldı.**
Böylece tam deneyin sonuçları geçerli kalır ve iki CBS arasındaki fark yalnızca heuristiğe
bağlanabilir. Gerçek mesafe diğer ajanları yok saydığı için kabul edilebilir ve tutarlıdır,
Manhattan'dan hiçbir zaman küçük değildir. Tablo her ajan için bir kez hesaplanır; süreye
dahildir, açılan düğüm sayısına dahil değildir. *Önder*

**04.12.2026 · CBS izi · `cbs_node` olayına üst düğüm ve düğümü oluşturan kısıt eklendi.**
Arayüzün kısıt ağacını çizebilmesi için. Kök düğümün olayı ve `constraint` olayları
değişmedi. *Önder*

## Görselleştirme

**01.12.2026 · Arayüz · Arayüz algoritmalara yalnızca `ALGORITHMS` sözlüğü ve `Result.trace`
üzerinden erişir, `mapf/` altında hiçbir şeyi değiştirmez.**
Yeni bir yöntem eklendiğinde arayüzde kod değişmeden 1-4 tuşlarıyla ve C tablosunda
görünür. Algoritma tarafında çalışanlar arayüzü beklemek zorunda kalmaz. *Önder*

**01.12.2026 · Arayüz · Çözücüler ayrı bir iş parçacığında çalışır, sonuçlar kuyruk ile
ana döngüye aktarılır.**
Ortak A* birkaç saniye sürebiliyor, aynı döngüde çalışsa pencere donuyordu. Aynı anda tek
çözücü çalışır. *Önder*

**01.12.2026 · Arama izi · Geri sarma her olayı tek tek geri alır, izi baştan oynatmaz.**
CBS izleri yüzlerce olay olabiliyor (demo_1'de 700'den fazla). Her geri adımda baştan
oynatmak yavaştı, geri alma ile ileri ve geri sarma aynı hızda. *Önder*

**01.12.2026 · Görünüm · Ajan renkleri için Okabe-Ito paleti.**
Renk körlüğü olan biri de ajanları ayırt edebilir. Çakışmalar için ayrı bir kırmızı
kullanılır, ajan renkleriyle karışmaz. *Önder*

**01.12.2026 · Ölçüm · Arayüzdeki süreler yalnızca fikir vermek içindir.**
Arayüz çizimle aynı süreçte çalıştığı için süreler biraz sapabilir. Rapordaki bütün
ölçümler `experiments.run` ile alınır. *Önder*

**03.12.2026 · Demo · demo_2 olarak corridor örneği seçildi.**
Öncelikli planlamanın tam olmadığını en küçük haritada gösteriyor: ajan 0 önce planlanınca
koridoru kapatıyor. Ortak A* ve CBS'nin cep hücresini kullanması ekranda kolayca görülüyor.
*Önder*

**03.12.2026 · Demo · demo_3 olarak 8x8, %20 engel, 5 ajan, tohum 19 seçildi.**
Deneylerdeki ayarlarla aynı türden bir örnek. Öncelikli planlama optimal değil (39), CBS
optimumu (35) hemen buluyor, ortak A* aynı sonuca 2-3 saniyede ulaşıyor. Üç yöntemin farkı
tek tabloda görülüyor. Beklenen sonuçlar `tests/test_viz_demos.py` ile kontrol edilir. *Önder*

**04.12.2026 · Arama izi · CBS kısıt ağacı ızgaranın yanında açılır (V tuşu).**
Ağaç ızgaranın yerine değil yanına çizilir; alt seviyenin açtığı hücreler ile üst seviyenin
düğümleri aynı anda izlenir, CBS'nin iki seviyesi tek ekranda anlatılır. Ağaç sıklaştıkça
önce etiketler, sonra maliyetler gizlenir; yüzlerce düğümde kartın dışına taşmaz. *Önder*

**04.12.2026 · Demo · demo_4 olarak 7x13 depo haritası ve 8 ajan seçildi.**
Projenin çıkış noktası olan depo düzenini gösteriyor ve yöntemleri tek tabloda sıralıyor:
öncelikli planlama 79, yeniden başlatmalı hali 73, greedy CBS 69; LNS, CBS ve BFS heuristikli
CBS optimum 66. Ortak A* sekiz ajanda süre sınırına takılıyor. *Önder*
