# Çalışma rehberi

Bu rehber, kodumuzu GitHub'da nasıl paylaştığımızı adım adım anlatır.
Komutlar terminale tek tek, yazıldığı gibi girilir. `<...>` ile gösterilen yerler
kendi bilgilerinizle değiştirilir.

## Önce temel fikir: kod neden "main'de görünmüyor"?

Yazdığınız kod üç aşamadan geçer ve her aşama ayrı bir komut ister:

| Aşama | Komut | Kod nerede? |
|---|---|---|
| 1. Kaydetme | `git commit` | Yalnızca sizin bilgisayarınızda |
| 2. Gönderme | `git push` | GitHub'da, ama sizin dalınızda |
| 3. Birleştirme | Pull Request + Merge | GitHub'da `main` dalında, herkes görür |

Kod `main`'de görünmüyorsa bu üç adımdan biri eksik kalmıştır. Sık görülen durumlar:

- **Commit attım ama GitHub'da yok.** `git push` yapılmamış.
- **Push ettim ama main'de yok.** Kod kendi dalınızda duruyor; Pull Request açılıp birleştirilmemiş.
- **Arkadaşım birleştirdi ama bende yok.** Kendi bilgisayarınızı güncellemediniz: `git switch main` ve ardından `git pull`.
- **GitHub sayfasında göremiyorum.** Sayfanın sol üstündeki dal seçicisinde `main` seçili olmayabilir.

## Bir kez yapılacak kurulum

1. GitHub'dan gelen davet e-postasını kabul edin. Kabul edilmeyen davetle depoya erişilemez.
2. Git'i ve GitHub CLI'ı kurun:
   - macOS: `brew install git gh`
   - Windows: [git-scm.com](https://git-scm.com) ve [cli.github.com](https://cli.github.com)
3. GitHub hesabınıza bağlanın. Sorulara varsayılan cevapları verin, tarayıcıda onaylayın:
   ```sh
   gh auth login
   ```
4. Kimliğinizi bir kez tanımlayın. Commit'lerde bu isim görünür:
   ```sh
   git config --global user.name "<Ad Soyad>"
   git config --global user.email "<GitHub e-posta adresiniz>"
   ```
5. Depoyu indirin ve ortamı kurun:
   ```sh
   gh repo clone caglarfidan/inf444-mapf
   cd inf444-mapf
   python3 -m venv .venv
   source .venv/bin/activate          # Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   pytest
   ```
   `pytest` sonunda `passed` yazıyorsa kurulum tamamdır.

## Her iş için akış

Bir "iş", tek başına anlamlı bir parçadır: uzay-zaman A*, harita editörü, formalizasyon
metni gibi. Her iş kendi dalında yapılır.

**1. Güncel main'den başlayın.** Her işe başlamadan önce:
```sh
git switch main
git pull
```

**2. İş için yeni bir dal açın.** Dal adı `isim/iş` biçimindedir:
```sh
git switch -c ahmet/uzay-zaman-astar
```

**3. Çalışın ve ara ara kaydedin.** Mantıklı her adımda bir commit atın:
```sh
git add -A
git commit -m "Uzay-zaman A* için kısıt tablosu"
```
Commit mesajı yapılan işi kısaca, Türkçe anlatır.

**4. Testleri çalıştırın.** Hepsi geçmeden bir sonraki adıma geçmeyin:
```sh
pytest
```

**5. Dalı GitHub'a gönderin ve Pull Request açın:**
```sh
git push -u origin ahmet/uzay-zaman-astar
gh pr create --fill
```

**6. Birleştirin.** Bir ekip arkadaşı göz attıktan sonra:
```sh
gh pr merge --merge --delete-branch
```
Bu komut kodu `main`'e ekler ve artık gerekmeyen dalı siler.

**7. Bilgisayarınızı güncelleyin:**
```sh
git switch main
git pull
```
Kod artık `main`'de; herkes `git pull` ile alabilir.

## Kurallar

- `main` üzerinde doğrudan çalışılmaz ve commit atılmaz.
- Her iş ayrı dalda yapılır; bir dal tek bir işi içerir.
- Testler geçmeden Pull Request birleştirilmez.
- `git push --force` kullanılmaz.
- `.venv`, büyük deney çıktıları ve kişisel dosyalar depoya eklenmez.
- İş bitince grupta haber verilir: "uzay-zaman A* main'de".

## Sorun çıkarsa

**`git pull` sırasında "conflict" uyarısı.** İki kişi aynı dosyanın aynı yerini
değiştirmiştir. Hiçbir şeyi silmeden durun ve grupta yazın; birlikte çözülür.

**"Your local changes would be overwritten" uyarısı.** Kaydedilmemiş değişiklikleriniz
var. Önce commit atın, sonra komutu tekrarlayın.

**Hangi daldayım, neyi değiştirdim?**
```sh
git status
```
Bu komut her zaman güvenlidir ve durumu özetler.
