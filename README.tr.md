![Modüler bir Kotlin ve Jetpack Compose araç setinin soyut çizimi](docs/assets/skills-header.webp)

[English](README.md) | **Türkçe**

> Bu belge [`README.md`](README.md) dosyasının Türkçe çevirisidir. İki sürüm
> arasında fark olursa İngilizce sürüm geçerlidir.

# Skills

Kotlin, Jetpack Compose, Android geliştirme ve kanıta dayalı yazım için bir
skill seti.

Bu depo aynı zamanda taşınabilir bir [Agent Plugins](https://agent-plugins.org/)
v1.0.0 paketidir. Uyumlu istemciler kökteki [`plugin.json`](plugin.json)
dosyasını ve [`skills/`](skills/) altındaki doğrudan skill dizinlerini bulur.

## Kurulum

Tüm skill'leri skills CLI ile birlikte kurun:

```sh
npx skills add chrisbanes/skills --skill '*'
```

Paylaşılan referanslar, onların sahibi olan skill'lerin içinde bulunur. Tüm
skill'leri seçmek bu bağlantıların erişilebilir kalmasını sağlar. İstemciniz
için eklentinin tamamını da kurabilirsiniz.

### Yükseltme ve seçerek kurulum

Deponun temizlik skill'inin adı artık `simplify-changes`. Kayıtlı
prompt'larınızı `$simplify-changes` ya da Claude Code'daki eklenti adıyla
nitelenmiş komutu kullanacak şekilde güncelleyin. Claude Code'un yerleşik
`/simplify` komutu kullanılmaya devam eder.

Skill'leri tek tek kuruyorsanız, kullandığınız referansların ve iş akışı
adımlarının sahibi olan skill dizinlerini de ekleyin. Tablo doğrudan
bağımlılıkları listeler. Kullandığınız iş akışları için kurduğunuz her
skill'in bağımlılıklarını izleyin.

| Seçilen skill | Yardımcı skill'ler |
|---|---|
| `compose-animations` | `compose-performance`, `compose-state-and-effects` |
| `compose-component-design` | `compose-animations`, `compose-performance`, `compose-state-and-effects`, `compose-ui-testing-patterns` |
| `compose-focus-navigation`, `compose-ui-testing-patterns` | Her biri diğerine bağlantı verir |
| `compose-performance` | `compose-component-design`, `compose-state-and-effects`, `gradle-run` |
| `compose-state-and-effects` | `compose-focus-navigation`, `compose-performance`, `compose-ui-testing-patterns` |
| `kotlin-api-design` | `compose-component-design`, `compose-performance`, `compose-state-and-effects`, `kotlin-control-flow` |
| `kotlin-concurrency-and-flow` | `compose-state-and-effects`, `gradle-run`, `kotlin-control-flow` |
| `kotlin-control-flow` | `gradle-run`, `kotlin-api-design`, `kotlin-concurrency-and-flow` |
| `gradle-run`, `simplify-changes` | Yönlendirme ve devir için `delegation` |
| `implement-with-subagents` | Yönlendirme ve devir için `delegation`, sınır doğrulaması için `to-plan`, inceleme yöntemi için `lead-task` |
| `release-kotlin-library` | `changelog`, `gradle-run` |
| `orchestrate` | `lead-task`, `to-plan`, `delegation`, `implement-with-subagents`, `shepherd`, `simplify-changes` |
| `lead-task` | `orchestrate`, `to-plan`, `delegation`, `implement-with-subagents`, `shepherd`, `simplify-changes` |
| `shepherd` | Onarım rehberliği için `lead-task`, log yardımcıları için `delegation`, issue kapatma kurtarması ve GitLab aday kontrolleri için `orchestrate` |
| `to-plan` | Tracker işlemleri ve paylaşılan tracker ayarları için `orchestrate`, saklanan inceleme bağlantıları için `lead-task` |
| `using-chrisbanes-skills` | Seçilen [rotanın](skills/using-chrisbanes-skills/SKILL.md#common-routes) skill'i |

### Eklenti kurulumu

Claude Code için:

```
/plugin marketplace add chrisbanes/skills
/plugin install chrisbanes-skills@chrisbanes-skills
```

Ya da Codex eklentisi olarak kurun:

```
codex plugin marketplace add chrisbanes/skills --ref main
codex plugin add chrisbanes-skills@chrisbanes-skills
```

Deponun ledger'ı varsa, oturum devam ettirildiğinde ya da context
sıkıştırıldığında Claude Code ve Codex, bir `orchestrate` liderine veya bir
`lead-task` görev liderine durumunu yeniden kurmasını hatırlatabilir. Hook
yerel Git ref'lerini ve Node.js'i kullanır. Codex'te hook'un çalışabilmesi için
önce eklenti hook'una güvenmeniz gerekir.

Ya da OpenCode V2 eklentisi olarak kurun (2.0.22 veya daha yeni):

```json
{
  "plugins": ["chrisbanes-skills@git+https://github.com/chrisbanes/skills.git"]
}
```

OpenCode V1 1.18.29 veya daha yeni sürümler `plugins` yerine `plugin`
kullanır. Ayrıntılar için [`.opencode/INSTALL.md`](.opencode/INSTALL.md)
dosyasına bakın.

Ya da Antigravity eklentisi olarak kurun:

```
agy plugin install https://github.com/chrisbanes/skills
```

### Harici skill sağlayıcıları

Bu depodaki skill'lerin çoğu kendi kendine yeterlidir. Aşağıdaki iş akışları
başka depolardaki skill'lerle birlikte çalışır. `chrisbanes/skills` kurulumu
bunları kurmaz ve iş akışları da bunları hiçbir zaman örtük olarak kurmaz.

| Kullanan | Gereksinim | Sağlayıcı | Kaynak ve kurulum |
|---|---|---|---|
| Kullanıcı veya depo TDD gerektirdiğinde [`implement-with-subagents`](skills/implement-with-subagents/SKILL.md) | Koşullu | Onaylı test sınırlarında `tdd` | [Matt Pocock'un skill'leri](https://github.com/mattpocock/skills): `npx skills add mattpocock/skills --skill tdd` |

Görevlendirilen bir inceleme görevi, onaylı kaynağa ve depo standartlarına
karşı bağımsız, salt okunur ve yeni başlatılmış tek bir reviewer kullanır.
Harici bir inceleme skill'i ya da issue tracker kurulumu gerekmez. İncelemeler,
incelenen production yollarını ve sınır durumlarını, ayrıca önemli
belirsizlikleri içerir. Yetkili
[davranışsal inceleme ve onarım prosedürü](skills/lead-task/references/behavioral-review.md);
ilişkili sınır onarımlarını, genişletmeden önce hassas fixture kalibrasyonunu,
render tüketicilerinin izlenmesini, tekrarlanan harici bulguları ve tarayıcı
teşhisini kapsar. Planlama ve uygulama
[sınır doğrulama kuralını](skills/to-plan/references/boundary-validation.md)
da paylaşır.

Teslim ve planlama, etkilenen mevcut testleri paylaşılan yapının tüketicileri
ve yapısal denetimler aracılığıyla seçer. Henüz oturmamış fixture'lar, kabul
matrisini genişletmeden önce tek bir hassas durum oluşturur. Oturmuş
fixture'lar geçerli kanıtı yeniden kullanır.

`implement-with-subagents` içindeki inceleme modu bu harici skill'leri
gerektirmez.

## Skill'ler

### Buradan başlayın

- Compose state veya effect'leri üzerinde mi çalışıyorsunuz? [`compose-state-and-effects`](skills/compose-state-and-effects/SKILL.md) ile başlayın.
- Recomposition, stability veya jank mı araştırıyorsunuz? [`compose-performance`](skills/compose-performance/SKILL.md) ile başlayın.
- Android benchmark konfigürasyonlarını ya da ölçülmüş bir Android varsayılanını mı karşılaştırıyorsunuz? [`android-benchmark-comparison`](skills/android-benchmark-comparison/SKILL.md) ile başlayın.
- Flow veya coroutine mimarisini mi inceliyorsunuz? [`kotlin-concurrency-and-flow`](skills/kotlin-concurrency-and-flow/SKILL.md) ile başlayın.

### Yönlendirme

- [`using-chrisbanes-skills`](skills/using-chrisbanes-skills/SKILL.md) — Kotlin ve Jetpack Compose işlerini odaklı skill'lere yönlendirir; ikinci bir skill'i yalnızca aynı değişiklikteki bağımsız bir karar için ekler.

### Benchmark

- [`android-benchmark-comparison`](skills/android-benchmark-comparison/SKILL.md) — fiziksel Android benchmark konfigürasyonlarını doğrulanmış kapsam, kontrollü koşullar, kararsız sıralamaların trace destekli teşhisi ve sınırları belirli sonuçlarla karşılaştırır.

### Jetpack Compose

#### State ve yan etkiler

- [`compose-state-and-effects`](skills/compose-state-and-effects/SKILL.md) — yerel UI state, ekran state holder'ları, Flow toplama, callback'ler, cleanup, navigation, snackbar, analytics ve focus istekleri için state sahipliğine ve effect yaşam döngüsüne karar verir.

#### Performans

- [`compose-performance`](skills/compose-performance/SKILL.md) — stability, deferred read'ler, composition sözleşmeleri ve fazlar arası geri yazmayı somut runtime kanıtından yola çıkarak teşhis eder.

#### UI API tasarımı ve layout

- [`compose-component-design`](skills/compose-component-design/SKILL.md) — değişken görsel bölgeleri çağıranın sağladığı slot'lar olan, çağıranın yerleştirebildiği Compose API'leri tasarlar.
- [`compose-animations`](skills/compose-animations/SKILL.md) — görünürlük, hedef değerler, koordineli geçişler ve içerik değişimleri için Compose animasyon API'lerini seçer; resmi quick guide ve karar ağacıyla uyumludur.
- [`compose-focus-navigation`](skills/compose-focus-navigation/SKILL.md) — klavye, TV, D-pad ve focus öncelikli Compose navigasyon davranışını tasarlar ve test eder.

#### Test

- [`compose-ui-testing-patterns`](skills/compose-ui-testing-patterns/SKILL.md) — düz UI testleri, semantics assertion'ları, key/focus testleri, MutableInteractionSource ile etkileşim state testleri, screenshot testleri ve entegrasyon testleri arasında seçim yapar.

### Kotlin

- [`kotlin-concurrency-and-flow`](skills/kotlin-concurrency-and-flow/SKILL.md) — coroutine, ham `Thread` ve `Executor` sahipliğini, iptali, Flow state/event modellemesini, paylaşımı, replay'i ve tek seferlik teslimatı inceler.
- [`kotlin-control-flow`](skills/kotlin-control-flow/SKILL.md) — subject'li `when`, guard koşulları, sealed exhaustiveness, smart cast'ler, nullable dallanma ve early return'lerle Kotlin dallanmasını yazar ve inceler.
- [`kotlin-api-design`](skills/kotlin-api-design/SKILL.md) — fonksiyon sahiplerini, anlamsal domain tiplerini ve Kotlin Multiplatform platform sınırlarını seçer.

### Yazım

- [`changelog`](skills/changelog/SKILL.md) — Unreleased ya da belirtilen sürümün notlarını doğrulanmış geçmiş, issue/PR bağlantıları ve katkıda bulunan teşekkürleriyle uzlaştırır; elle düzenlenmiş metni ve prerelease geçmişini diller ve yayın sistemleri arasında korur.
- [`grounded-writing`](skills/grounded-writing/SKILL.md) — herkese açık geliştirici dokümantasyonunu ve kullanıcıya ait diğer metinleri, tek stil modeli olarak Chris Banes’in yazılarını kullanarak taslak haline getirir veya inceler; dahili rapor incelemelerini de kapsar. Kanıtı, formatı, yalnızca inceleme yetkisini ve önemli düzenlemelerdeki ölçülülüğü korur.

### İş akışları

- [`simplify-changes`](skills/simplify-changes/SKILL.md) — değişen kodu yeniden kullanım, daha basit mantık, verimlilik ve uygun soyutlamalar açısından inceler. Yalın bir çağrı bulguları raporlar. “Clean this up” denildiğinde değerli düzenlemeleri uygular ve kontrol eder.
- [`sharpen`](skills/sharpen/SKILL.md) — bir görevi, prompt'u, araştırmayı veya tekrarlanan bir iş akışını planlama ya da yürütmeden önce açıkça sorgular ve netleştirir. Birincil kaynakları, gerçek araçları, test edilebilir iddialar için bağımsız kontrolleri, açık ön koşullarla isteğe bağlı bakış açısı değiştirmeyi ve persona canlandırması olmadan yönteme dayalı kapsamı kullanır; kullanıcı onayı için durur ve zaten net olan görevleri değiştirmez.
- [`release-kotlin-library`](skills/release-kotlin-library/SKILL.md) — Kotlin kütüphanesi sürümlerinin hazırlık durumunu değerlendirir, sürümü hazırlar ve doğrular; `gradle-maven-publish-plugin` ön koşulunu kontrol eder, notlar için `changelog` kullanır, Metalava API snapshot'larını hazırlar ve depo kontrollerini ve yayın kapılarını izler.
- [`gradle-run`](skills/gradle-run/SKILL.md) — ajanın başlattığı her Gradle komutunu kompakt çıktı veren bir wrapper üzerinden çalıştırır; çalıştırma kimliğini ve sınırlı sonuçları workflow ID ile salt okunur durum sorgusuyla geri alır ve hataları isteğe bağlı inceleme yardımcılarıyla teşhis eder.
- [`delegation`](skills/delegation/SKILL.md) — adıyla veya tek satırlık kullanıcı düzeyi bir opt-in ile yüklenen, sağlayıcıdan bağımsız delegation rehberi. Host'un delegation yeteneklerini keşfeder; Codex, Claude Code ve Antigravity/Gemini model yönlendirmesini, tavsiye niteliğinde model ipuçlarıyla sağlayıcılar arası model seçimini, kurulu rollerin önceliğini, paralel brief'leri, bağımsız denetimleri ve liderin kabulünü kapsar.
- [`implement-with-subagents`](skills/implement-with-subagents/SKILL.md) — onaylanmış plandaki görevleri yürütür. Düzenlemeden önce her görevin runtime gereksinimlerini kontrol eder, tanımlanmış ajan görevlerini yönlendirir, başarısız kontrolleri etkilenen görevin sahibine geri gönderir ve her görev için kanıt raporlar. Bağımsız bir yürütücü, planı o görevi tanımladığında incelemeyi çalıştırır. Salt okunur orkestrasyon değerlendirmesi kullanılabilir olmaya devam eder.
- [`to-plan`](skills/to-plan/SKILL.md) — başlangıç noktasını yeşil CI ile kanıtlayan, gözlemlenebilir dilimlere, önemli sınır doğrulamasına ve çağıranın belirlediği incelemeye sahip, riske göre ölçeklenen uygulama planları oluşturur. Oturmuş tek adımlı bir konuşma planı düzenlemeyi, sınırları ve kabul kontrolünü kaydeder. Kimliği doğrulanmış entegrasyon değişikliklerini, tracker'a bağlı işaretçileri ve açık tüketici devirlerini destekler. Bağımsız issue planlaması `ready-for-agent` olmadan başlayabilir. Ayrı PR'lara tutarlı teslim edilebilir sınırlara göre karar verir.
- [`orchestrate`](skills/orchestrate/SKILL.md) — depo işini sohbetten, adı verilen issue'lardan ve yapılandırılmış bir board'dan yönetir. T3 Code üzerinde issue sonuçlarını bağımlılık sırasına göre kabul eder ve her birine bir görev lideri atar. Yeni BB kod görevlerine de bir görev lideri atanır. Depo lideri incelenmiş son commit'i doğrular ve merge'ün sahibidir.
- [`lead-task`](skills/lead-task/SKILL.md) — depo liderinin brief'ini doğrular, adı verilen işi gerektiği kadar teşhis edip planlar, bir uygulama worker'ını ve onun incelemesini koordine eder, PR teslimini doğrular ve issue kapatmayı uzlaştırır.
- [`shepherd`](skills/shepherd/SKILL.md) — açık PR ve MR'ları doğrudan controller içinde yoklar; salt okunur bir yardımcıyı yalnızca büyük bir başarısız log hakkındaki sınırlı bir soru için kullanır ya da yoklamak yerine host'un PR izleyicisinden gelen uyandırma olaylarını (Claude desktop'taki Auto-fix gibi) izler. Review yorumlarını önceliklendirir (GitLab tartışma yanıtı, çözme ve onay okumaları dahil) ve CI hatalarını etkilenen kontroller ve gerekli entegre aday doğrulamasıyla onarır; harici incelemeyi CI sırasında başlatırken son commit'teki merge kapılarını korur.

T3 Code üzerinde adı verilen bir issue veya issue ağacı için depo liderinden
bunu [`orchestrate`](skills/orchestrate/SKILL.md) aracılığıyla teslim etmesini
isteyin. Her sonuç kendi görev liderini alır; kendi PR'ı olmayan bir üst issue
için yalnızca kapatmadan sorumlu bir lider atanır. Tracker issue'su olmayan
yerel bir spec için tek bir plan hazırlamak üzere
[`to-plan`](skills/to-plan/SKILL.md) skill'ini konuşma modunda kullanın,
ardından planı yürütmek için
[`implement-with-subagents`](skills/implement-with-subagents/SKILL.md)
skill'ini kullanın. Yetki verildiğinde doğrulanmış entegrasyon dalından tek bir
MR açın.

Tracker'ı ve kod host'unu ayrı ayrı belirleyin.
[GitHub](skills/orchestrate/references/github-delivery.md),
[Jira Cloud](skills/orchestrate/references/jira-binding.md) ve
[GitLab](skills/orchestrate/references/gitlab-binding.md) binding'leri
desteklenen işlemleri belgeler. Jira ve GitLab offline olarak test edilir ve
production'da kullanılmaz.

Matt Pocock'un kurulumunu kullanan depolar, tracker ve triage ayarlarını
`docs/agents/issue-tracker.md` ve `docs/agents/triage-labels.md` aracılığıyla
`to-plan` ve `orchestrate` ile paylaşabilir. Bu dosyalara güvenilir depo
talimatlarından referans verin. T3 adı verilen issue yolu, bot'un commit'lediği
`docs/agents/orchestrate.md` bilgilerini kullanır. Mevcut yinelenen ayarlar,
birbiriyle uyumlu oldukları sürece bir arada bulunabilir. Bkz.
[paylaşılan yapılandırma kuralları](skills/orchestrate/references/provider-bindings.md#shared-repository-configuration).

Ajanlara iş devreden iş akışları
[worker seçimi ve devir referansını](skills/delegation/references/subagent-selection.md)
paylaşır. Her iş akışı kendi delegation tetikleyicisini, yetkisini ve kabul
kurallarını korur.
Uygulama modeli ve effort istekleri, `implement-with-subagents` ve `lead-task`
genelinde, teslim hızlı yolu dahil, düzenlemeyi yapan ajana uygulanır.
Görev lideri teslimi, uygulama aşamasında
[`implement-with-subagents`](skills/implement-with-subagents/SKILL.md)
skill'inin kurulu olmasını gerektirir.
Yürütücü, onaylanmış tek bir PR'ın görev grafiğini alır, sahipliği seçer ve
adayı her görev için kanıtla ve PR CI'ının çalıştıracağı adı verilen
kontrollerle birlikte geri döndürür. Teslim, ilk push'tan önce inceleme
görevinin aday commit'te geçtiğini doğrular. Görev lideri incelemeyi planlama
prompt'unda görevlendirir ya da onaylanmış bir plan incelemeyi içermiyorsa
teslim brief'inde sağlar. Açık bir çakışma plan sahibine gider. Kapsam
içindeki CI veya inceleme bulguları aynı yürütücüyü ve uygulama sahiplerini
devam ettirir.

Planlama ve kabul; davranışsal ön koşulları, paylaşılan dosya değişikliği
çakışmalarını ve nihai entegrasyon gereksinimlerini birbirinden ayırır. Planla
kanıtlanmış bağımsız hazırlık; açık dilim sahipliği, izin verilen
yollar/kaynaklar, odaklı kontroller ve paylaşılan düzenlemelerden önce bir
duraklama gerektirir. Yerel engelleyiciler, kabul edilmiş plan sıralaması,
kaynak izinleri ve nihai entegre doğrulama yine geçerlidir.

Worktree oluşturan iş akışları (`implement-with-subagents` ve `orchestrate`)
[checkout yaşam döngüsünü](skills/implement-with-subagents/references/checkout-lifecycle.md)
paylaşır.

### Başka bir makinede delegation

`delegation` içeren bir `chrisbanes-skills` revizyonunu kurun, ardından şu
satırı `~/.codex/AGENTS.md` (Codex), `~/.claude/CLAUDE.md` (Claude Code) veya
`~/.gemini/config/` altındaki global Antigravity kurallarınıza (ya da projedeki
`GEMINI.md`/`AGENTS.md` dosyasına) ekleyerek opt-in yapın:

```markdown
Use `chrisbanes-skills:delegation` before delegating work or deciding whether to delegate.
```

Bu satır olmadan skill yalnızca adıyla çağrıldığında yüklenir (Codex'te
`$chrisbanes-skills:delegation`, Claude Code'da
`/chrisbanes-skills:delegation` ya da Antigravity'de `delegation` adıyla
çağırarak). Açıklaması, bir görevin yalnızca delegation içermesi nedeniyle
yüklenmesini engeller. Özel Codex, Claude veya Antigravity ajan tanımları
gerekmez ve mevcut özel ajan sabitlemeleri geçerliliğini korur. Her makinede
kullanılabilir rolleri, model takma adlarını, effort kontrollerini ve izinleri
doğrulayın. Uygulama orkestrasyonunun sahibi `implement-with-subagents` olmaya
devam eder.

### Küme öncesi skill'lerden geçiş

Bu, geriye dönük uyumsuz bir sınıflandırma değişikliğidir. Kaldırılan giriş
noktalarını aşağıdaki gibi değiştirin:

| Kaldırılan skill'ler | Yerine gelen |
|---|---|
| `compose-state-authoring`, `compose-state-hoisting`, `compose-side-effects` | [`compose-state-and-effects`](skills/compose-state-and-effects/SKILL.md) |
| `compose-recomposition-performance`, `compose-stability-diagnostics`, `compose-state-deferred-reads` | [`compose-performance`](skills/compose-performance/SKILL.md) |
| `compose-modifier-and-layout-style`, `compose-slot-api-pattern` | [`compose-component-design`](skills/compose-component-design/SKILL.md) |
| `kotlin-coroutines-structured-concurrency`, `kotlin-flow-state-event-modeling` | [`kotlin-concurrency-and-flow`](skills/kotlin-concurrency-and-flow/SKILL.md) |
| `kotlin-functions`, `kotlin-types-value-class`, `kotlin-multiplatform-expect-actual` | [`kotlin-api-design`](skills/kotlin-api-design/SKILL.md) |

## Katkıda bulunma

Skill'ler `skills/<skill-name>/SKILL.md` yolunda, düz bir yapıda (dile göre iç içe olmadan) bulunur. SKILL.md frontmatter'ındaki `name:` alanı dizin adıyla eşleşmelidir.

Frontmatter, temel [Agent Skills spesifikasyonunu](https://agentskills.io/specification)
takip eden ve Claude Code ile Antigravity uyumluluğu için
`disable-model-invocation` alanına izin veren
[`skills.schema.json`](skills.schema.json) dosyasına göre doğrulanır.
`name` ve `description` zorunludur; taşınabilir isteğe bağlı alanlar `license`,
`compatibility`, `metadata` ve `allowed-tools`'dur. Yalnızca açıkça çağrılan
iş akışı skill'leri bu politikayı Codex'in `agents/openai.yaml` dosyasında da
yansıtır.

### Sürümler

Sürüm numaraları CalVer kullanır: ay veya gün değerleri sıfırla
doldurulmadan `YYYY.M.D`, `YYYY.M.D.N` ya da `YYYY.M.D.NN`. Örneğin günün ilk
sürümü için `2026.6.17`, aynı gün başka bir sürüm için `2026.6.17.1` veya
`2026.6.17.01` kullanın. Tek basamaklı günlük sürüm numaraları sıfırla
doldurulmuş biçime normalize edilir; bu nedenle iki girdi de `2026.6.17.01`
sonucunu verir.

Kökteki `plugin.json`, `.claude-plugin/plugin.json`, `.codex-plugin/plugin.json`,
`package.json` ve yeni Git sürüm etiketlerini aynı sürümde tutun.
Bu politikadan önceki sıfırla doldurulmuş mevcut etiketler, sıfırsız manifest
sürümüne karşılık gelir; yani `2026.06.16`, `2026.6.16` sürümüne karşılık
gelir. Sürümleri yalnızca kurulabilir bir sürüm yayınlarken yükseltin.

Bir sürüm yayınlamak için GitHub Actions'taki **Release** iş akışını
çalıştırın. Bugünün kullanılmamış bir sonraki UTC sürümünü seçmek için sürüm
girdisini boş bırakın ya da isteğe bağlı olarak bir veya iki basamaklı günlük
sürüm numarasıyla belirli bir CalVer değeri verin. Commit, etiket veya GitHub
sürümü oluşturmadan doğrulamak için dry-run seçeneğini kullanın.
Otomatik numaralandırma mevcut etiketleri ve sürümleri kontrol eder: ilk sürüm
`YYYY.M.D` kullanır, sonraki sürümler en yüksek günlük son eki `.99`'a kadar
artırır. Boşluklar yeniden kullanılmaz. Tüm günlük numaralar tükenirse iş
akışı başarısız olur ve açık bir sürüm ya da başka bir günde yapılacak bir
sürüm gerektirir.

Aynı iş akışı her gece (02:17 UTC) de çalışır. Yalnızca son etiketten bu yana
`skills/`, `hooks/`, eklenti manifestleri, `.opencode/`, `.agents/`,
`plugin.json` veya `package.json` değiştiyse sürüm yayınlar. Aksi halde sürüm
yayınlamadan çıkar.

Yerel doğrulama için Node.js 22 ve [uv](https://docs.astral.sh/uv/getting-started/installation/) kurun.
uv, `pyproject.toml` dosyasına göre gerektiğinde Python 3.11 veya daha yeni bir sürümü kurar.

Push etmeden önce doğrulama kontrollerini çalıştırın.

```sh
npm ci
npm run references:check
npm run lint
npm run evals:validate
npm test
```

CI bu kontrolleri her PR için çalıştırır.

Yerel `npm test` ve `-n` kullanan pytest çalıştırmaları, varsayılan olarak
çalıştırma başına en fazla dört xdist worker ile sınırlıdır. Başka işler
çalışırken sınırı düşürmek için `PYTEST_ADDOPTS=--maxprocesses=2 npm test`
kullanın. Odaklı ve seri bir çalıştırma için
`uv run --locked python -m pytest -n 0 path/to/test.py` kullanın. CI, yerel
sınır devre dışıyken `-n auto` kullanır.

Gradle fixture doğrulayıcılarını çalıştırmak için JDK 21 ile `npm run test:integration` çalıştırın.

Bir sınıflandırma değişikliği için kalıcı
[küme davranışı değerlendirmesini](tests/cluster-behavior.md) de çalıştırın.
Bu değerlendirme; yönlendirmeyi, gerekli referansları, güvenlik önlemlerini,
istisnaları ve bitiş kapılarını ajana açık arayüzde kontrol eder.

Bir sürüm yayınlamadan önce değişen skill'ler için tavsiye niteliğindeki
değerlendirmeleri elle çalıştırın. Etkilenen her suite'i seçin; paylaşılan
değerlendirme altyapısı değiştiğinde, o değişiklikten etkilenen her suite'i
dahil edin. Her suite'i hedeflenen filtrelerle ve güncel subject ve judge
maliyet varsayımlarıyla önizleyin:

```sh
uv run --locked python evals/run.py plan \
  --suite <suite> \
  --skill <changed-skill> \
  --model <model> \
  --reasoning <effort> \
  --judge-model <judge-model> \
  --judge-reasoning <effort> \
  --subject-cost-per-call-usd <amount> \
  --judge-cost-per-call-usd <amount> \
  --json
```

Değişen her skill için `--skill` parametresini tekrarlayın. `--case` filtresi
olmadan `--skill` parametresini atlamak, suite'teki kalibrasyon dışı tüm
durumları seçer. Kalibrasyon durumları, ID'lerini `--case` ile açıkça
vermediğiniz sürece hariç tutulur. JSON çıktısındaki `case_ids` alanını
inceleyin ve çağrı sayılarını ve tahmini maliyeti gözden geçirmeden önce
seçilen durumların hedeflenen kapsamla eşleştiğini doğrulayın. `plan`
önizlemesi yalnızca ilk denemelerin sayılarını ve maliyetini içerir.
Yürütme, her subject ve judge çağrısını otomatik olarak bir kez yeniden
deneyebilir. `--execute` öncesinde, çağrı başına bir yeniden denemeyi
karşılamak için önizlenen subject çağrılarının, judge çağrılarının ve tahmini
maliyetin iki katına kadar açık maliyet onayı alın. Eşleşen `run` komutunu elle
çalıştırın. Geçersiz veya sonuçsuz sonuçları raporlayın. Herhangi bir yeniden
çalıştırmadan önce tekrar önizleyin, `case_ids` alanını inceleyin, çağrıları ve
maliyeti gözden geçirin ve aynı yeniden deneme payı için yeni onay alın.
Sonuçlar tavsiye niteliğinde kalır, sürüm kapısı değildir. Suite seçimi ve
komut seçenekleri için [`evals/README.md`](evals/README.md) dosyasına bakın.

## Skill'leri değerlendirme

Tavsiye niteliğindeki değerlendirici, gerçek kodlama işlerinden modellenmiş
somut senaryoları beklenen sonuçlar ve değişiklik gerektirmeyen kontrol
durumlarıyla test eder. Skill'siz, skill'in zorlandığı ve otomatik
yönlendirmeli çalıştırmaları karşılaştırır. **Baseline** ve **automatic**,
otomatik etkinleştirmeye uygun durumları kullanır; **restraint** ise bir
skill'in gereksiz bir değişiklik yapmadığını kontrol eder. Skor kartları ayrıca
subject tarafındaki token'ları, tool çağrılarını, tamamlanan turları, geçen
süreyi ve başarılı sonuç başına toplam denenen işi karşılaştırır. Tablo, her
skill ve doğruluk metriği için mevcut en son sonucu raporlar.
Bu skorlar, yüksek reasoning ile
[`gpt-6-luna`](https://developers.openai.com/api/docs/models/gpt-6-luna)
kullanılarak üretilmiş ve yüksek reasoning ile
[`gpt-6-sol`](https://developers.openai.com/api/docs/models/gpt-6-sol)
tarafından değerlendirilmiştir. Sonuçlar modele ve reasoning düzeyine
özgüdür; diğer konfigürasyonlar farklı performans gösterebilir. İnsan denetim
kuyruğu açık kalmaya devam ediyor. Bunlar merge veya sürüm kapısı değildir.
Subject ve judge varsayılan olarak Codex üzerinde çalışır ya da
`--runtime claude` ve `--judge-runtime claude` ile Claude Code üzerinde
çalışır; Claude çalıştırmaları depo dışında bir `--output-dir` gerektirir.
Değerlendirme kurulumu ve tekrarlanabilirlik için
[`evals/README.md`](evals/README.md) dosyasına bakın.

Skill revizyonu uyumluluk kontrolleri, eski ve revize edilmiş talimatları her
model içinde, bu benchmark skorlarından ayrı olarak karşılaştırır. Astra ve 5.6
kapsamı ve mevcut kanıt sınırları için
[iş akışı uyumluluk kaydına](evals/artifacts/2026-09-06-workflow-model-compatibility.md)
bakın.

| Skill | Baseline | Automatic | Restraint |
| --- | ---: | ---: | ---: |
| [`compose-animations`](skills/compose-animations/SKILL.md) | 75.0% | 100.0% | 100.0% |
| [`compose-component-design`](skills/compose-component-design/SKILL.md) | 86.7% | 100.0% | 100.0% |
| [`compose-focus-navigation`](skills/compose-focus-navigation/SKILL.md) | 33.3% | 100.0% | 100.0% |
| [`compose-performance`](skills/compose-performance/SKILL.md) | 83.3% | 100.0% | 100.0% |
| [`compose-state-and-effects`](skills/compose-state-and-effects/SKILL.md) | 83.3% | 100.0% | 100.0% |
| [`compose-ui-testing-patterns`](skills/compose-ui-testing-patterns/SKILL.md) | 55.6% | 100.0% | 100.0% |
| [`gradle-run`](skills/gradle-run/SKILL.md) | 41.7% | 100.0% | 100.0% |
| [`kotlin-api-design`](skills/kotlin-api-design/SKILL.md) | 58.3% | 100.0% | 100.0% |
| [`kotlin-concurrency-and-flow`](skills/kotlin-concurrency-and-flow/SKILL.md) | 44.4% | 100.0% | 100.0% |
| [`kotlin-control-flow`](skills/kotlin-control-flow/SKILL.md) | 33.3% | 100.0% | 100.0% |
| [`android-benchmark-comparison`](skills/android-benchmark-comparison/SKILL.md) | 33.3% | 100.0% | 100.0% |
| [`changelog`](skills/changelog/SKILL.md) | — | — | — |
| [`orchestrate`](skills/orchestrate/SKILL.md) | — | — | — |
| [`lead-task`](skills/lead-task/SKILL.md) | — | — | — |
| [`grounded-writing`](skills/grounded-writing/SKILL.md) | 0.0% | 100.0% | 100.0% |
| [`implement-with-subagents`](skills/implement-with-subagents/SKILL.md) | — | — | 100.0% |
| [`release-kotlin-library`](skills/release-kotlin-library/SKILL.md) | 0.0% | 100.0% | 100.0% |
| [`sharpen`](skills/sharpen/SKILL.md) | — | — | — |
| [`shepherd`](skills/shepherd/SKILL.md) | — | — | 100.0% |
| [`simplify-changes`](skills/simplify-changes/SKILL.md) | — | — | — |
| [`delegation`](skills/delegation/SKILL.md) | — | — | — |
| [`to-plan`](skills/to-plan/SKILL.md) | — | — | 100.0% |

`android-benchmark-comparison`, `compose-state-and-effects`,
`compose-ui-testing-patterns`, `gradle-run`, `grounded-writing`, `kotlin-api-design`,
`kotlin-concurrency-and-flow`, `kotlin-control-flow` ve
`release-kotlin-library` automatic hücreleri ile `to-plan` restraint hücresi
daha sonraki odaklı kanıtları kullanır. Baseline ve verimlilik değerleri
suite'in tamamını kullanır. Köken bilgisi ve kalan başarısızlıklar için
[iyileştirme sonuç kaydına](evals/artifacts/2026-09-24-gpt6-improvement-results.md),
[hedefli deneme kaydına](evals/artifacts/2026-09-24-gpt6-targeted-100-probes.md)
ve [satır içi onarım kaydına](evals/artifacts/2026-09-24-gpt6-inline-repair-results.md)
bakın.

### Skill verimliliği

Değerler çalıştırma başına medyanlardır; baseline → automatic biçiminde,
ardından automatic yüzde değişimiyle verilir. Yalnızca subject tarafını
kapsayan bu ölçümler, her suite için mevcut en son, eksiksiz ve aynı
çalıştırmaya ait kanıtı kullanır; başarısız çalıştırmaları ve negatif
kontrolleri de içerir. Baseline'dan automatic'e verimlilik karşılaştırmaları
yalnızca otomatik etkinleştirmeye uygun durumları kullanır. Birden fazla
skill içeren senaryolar hedeflenen her skill satırına katkıda bulunur. Bir tur,
tamamlanmış tek bir üst düzey turdur (bir Codex `turn.completed` ya da bir
Claude Code `result`); süre ortama duyarlı olmaya devam eder.
Çalıştırma köken bilgisi ve yerel skor kartı yolları
[GPT-6 iyileştirme sonuç kaydında](evals/artifacts/2026-09-24-gpt6-improvement-results.md)
bulunur.

| Skill | Token / çalıştırma | Tool çağrısı / çalıştırma | Tur / çalıştırma | Süre / çalıştırma |
| --- | ---: | ---: | ---: | ---: |
| [`compose-animations`](skills/compose-animations/SKILL.md) | 58.6k → 85.4k (+46%) | 4 → 5 (+25%) | 1 → 1 (+0%) | 28.2s → 34.8s (+23%) |
| [`compose-component-design`](skills/compose-component-design/SKILL.md) | 48.7k → 73.4k (+51%) | 4 → 5 (+25%) | 1 → 1 (+0%) | 24.4s → 29.5s (+21%) |
| [`compose-focus-navigation`](skills/compose-focus-navigation/SKILL.md) | 59.1k → 84.9k (+44%) | 5 → 5 (+0%) | 1 → 1 (+0%) | 28.9s → 36.6s (+27%) |
| [`compose-performance`](skills/compose-performance/SKILL.md) | 49.1k → 85.0k (+73%) | 4 → 5 (+25%) | 1 → 1 (+0%) | 26.4s → 31.8s (+21%) |
| [`compose-state-and-effects`](skills/compose-state-and-effects/SKILL.md) | 60.1k → 89.0k (+48%) | 4 → 5 (+25%) | 1 → 1 (+0%) | 28.2s → 37.8s (+34%) |
| [`compose-ui-testing-patterns`](skills/compose-ui-testing-patterns/SKILL.md) | 60.2k → 84.2k (+40%) | 5.5 → 5 (-9%) | 1 → 1 (+0%) | 27.1s → 26.8s (-1%) |
| [`gradle-run`](skills/gradle-run/SKILL.md) | 59.8k → 104.3k (+75%) | 4 → 7 (+75%) | 1 → 1 (+0%) | 27.6s → 45.3s (+64%) |
| [`kotlin-api-design`](skills/kotlin-api-design/SKILL.md) | 60.1k → 83.9k (+40%) | 4 → 5 (+25%) | 1 → 1 (+0%) | 32.8s → 38.8s (+18%) |
| [`kotlin-concurrency-and-flow`](skills/kotlin-concurrency-and-flow/SKILL.md) | 60.0k → 74.0k (+23%) | 4 → 5 (+25%) | 1 → 1 (+0%) | 26.5s → 28.0s (+6%) |
| [`kotlin-control-flow`](skills/kotlin-control-flow/SKILL.md) | 60.9k → 83.9k (+38%) | 5 → 5 (+0%) | 1 → 1 (+0%) | 26.2s → 38.5s (+47%) |
| [`android-benchmark-comparison`](skills/android-benchmark-comparison/SKILL.md) | 46.9k → 53.8k (+15%) | 3 → 3 (+0%) | 1 → 1 (+0%) | 23.2s → 35.0s (+51%) |
| [`grounded-writing`](skills/grounded-writing/SKILL.md) | 35.6k → 56.9k (+60%) | 2 → 4 (+100%) | 1 → 1 (+0%) | 23.2s → 22.1s (-5%) |
| [`release-kotlin-library`](skills/release-kotlin-library/SKILL.md) | 70.2k → 88.3k (+26%) | 4 → 5 (+25%) | 1 → 1 (+0%) | 42.1s → 43.9s (+4%) |

### Claude Code

Claude Code: Claude Code üzerinde, yüksek effort ile `claude-haiku-5-5`,
yüksek effort ile `claude-sonnet-5-5` tarafından değerlendirilmiştir. Metrikler
yukarıdaki gibi tanımlanır ve `—` kayıtlı sonucu olmayan hücreyi işaretler.
Çalıştırma köken bilgisi ve skor kartları
[Claude Code sonuç kaydında](evals/artifacts/2026-10-19-claude-haiku-5-5-sonnet-judge-results.md)
bulunur.

| Skill | Baseline | Automatic | Restraint |
| --- | ---: | ---: | ---: |
| [`compose-animations`](skills/compose-animations/SKILL.md) | 91.7% | 100.0% | 100.0% |
| [`compose-component-design`](skills/compose-component-design/SKILL.md) | 86.7% | 100.0% | 100.0% |
| [`compose-focus-navigation`](skills/compose-focus-navigation/SKILL.md) | 100.0% | 100.0% | 100.0% |
| [`compose-performance`](skills/compose-performance/SKILL.md) | 91.7% | 100.0% | 100.0% |
| [`compose-state-and-effects`](skills/compose-state-and-effects/SKILL.md) | 79.2% | 95.8% | 100.0% |
| [`compose-ui-testing-patterns`](skills/compose-ui-testing-patterns/SKILL.md) | 88.9% | 100.0% | 100.0% |
| [`gradle-run`](skills/gradle-run/SKILL.md) | 16.7% | 83.3% | 100.0% |
| [`kotlin-api-design`](skills/kotlin-api-design/SKILL.md) | 91.7% | 91.7% | 100.0% |
| [`kotlin-concurrency-and-flow`](skills/kotlin-concurrency-and-flow/SKILL.md) | 72.2% | 100.0% | 100.0% |
| [`kotlin-control-flow`](skills/kotlin-control-flow/SKILL.md) | 61.1% | 94.4% | 100.0% |
| [`android-benchmark-comparison`](skills/android-benchmark-comparison/SKILL.md) | 33.3% | 100.0% | 100.0% |
| [`changelog`](skills/changelog/SKILL.md) | — | — | — |
| [`orchestrate`](skills/orchestrate/SKILL.md) | — | — | — |
| [`lead-task`](skills/lead-task/SKILL.md) | — | — | — |
| [`grounded-writing`](skills/grounded-writing/SKILL.md) | 0.0% | 100.0% | 100.0% |
| [`implement-with-subagents`](skills/implement-with-subagents/SKILL.md) | — | — | 100.0% |
| [`release-kotlin-library`](skills/release-kotlin-library/SKILL.md) | 16.7% | 100.0% | 100.0% |
| [`sharpen`](skills/sharpen/SKILL.md) | — | — | — |
| [`shepherd`](skills/shepherd/SKILL.md) | — | — | 100.0% |
| [`simplify-changes`](skills/simplify-changes/SKILL.md) | — | — | — |
| [`delegation`](skills/delegation/SKILL.md) | — | — | — |
| [`to-plan`](skills/to-plan/SKILL.md) | 16.7% | 100.0% | 100.0% |

Aynı konfigürasyon için çalıştırma başına medyanlar, baseline → automatic:

| Skill | Token / çalıştırma | Tool çağrısı / çalıştırma | Tur / çalıştırma | Süre / çalıştırma |
| --- | ---: | ---: | ---: | ---: |
| [`compose-animations`](skills/compose-animations/SKILL.md) | 51.8k → 85.9k (+66%) | 6 → 8 (+33%) | 1 → 1 (+0%) | 47.7s → 46.4s (-3%) |
| [`compose-component-design`](skills/compose-component-design/SKILL.md) | 52.2k → 72.8k (+40%) | 6 → 6 (+0%) | 1 → 1 (+0%) | 30.2s → 35.2s (+16%) |
| [`compose-focus-navigation`](skills/compose-focus-navigation/SKILL.md) | 62.2k → 88.9k (+43%) | 7.5 → 8 (+7%) | 1 → 1 (+0%) | 44.6s → 56.9s (+27%) |
| [`compose-performance`](skills/compose-performance/SKILL.md) | 94.3k → 103.8k (+10%) | 8 → 9 (+12%) | 1 → 1 (+0%) | 45.0s → 51.3s (+14%) |
| [`compose-state-and-effects`](skills/compose-state-and-effects/SKILL.md) | 72.4k → 118.4k (+64%) | 7 → 9 (+29%) | 1 → 1 (+0%) | 39.4s → 51.3s (+30%) |
| [`compose-ui-testing-patterns`](skills/compose-ui-testing-patterns/SKILL.md) | 87.0k → 88.3k (+2%) | 10 → 8 (-20%) | 1 → 1 (+0%) | 39.3s → 44.7s (+13%) |
| [`gradle-run`](skills/gradle-run/SKILL.md) | 75.6k → 105.6k (+40%) | 6 → 5 (-17%) | 1 → 1 (+0%) | 36.3s → 29.9s (-18%) |
| [`kotlin-api-design`](skills/kotlin-api-design/SKILL.md) | 96.7k → 101.8k (+5%) | 8 → 9 (+12%) | 1 → 1 (+0%) | 45.4s → 53.5s (+18%) |
| [`kotlin-concurrency-and-flow`](skills/kotlin-concurrency-and-flow/SKILL.md) | 111.2k → 145.2k (+31%) | 9.5 → 10 (+5%) | 1 → 1 (+0%) | 47.1s → 50.4s (+7%) |
| [`kotlin-control-flow`](skills/kotlin-control-flow/SKILL.md) | 119.5k → 138.1k (+16%) | 10 → 10 (+0%) | 1 → 1 (+0%) | 41.3s → 44.1s (+7%) |
| [`android-benchmark-comparison`](skills/android-benchmark-comparison/SKILL.md) | 37.7k → 66.3k (+76%) | 3 → 3 (+0%) | 1 → 1 (+0%) | 22.0s → 22.6s (+3%) |
| [`grounded-writing`](skills/grounded-writing/SKILL.md) | 46.6k → 73.6k (+58%) | 3 → 5 (+67%) | 1 → 1 (+0%) | 19.2s → 28.3s (+47%) |
| [`release-kotlin-library`](skills/release-kotlin-library/SKILL.md) | 55.5k → 60.7k (+9%) | 5 → 3 (-40%) | 1 → 1 (+0%) | 43.6s → 54.9s (+26%) |
| [`to-plan`](skills/to-plan/SKILL.md) | 22.9k → 53.4k (+133%) | 2 → 4 (+100%) | 1 → 1 (+0%) | 9.4s → 21.8s (+132%) |

## Lisans

[Apache 2.0](LICENSE)
