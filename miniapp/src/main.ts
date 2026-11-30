import { authenticate, getProfile } from "./api";
import { normalizeLanguage, translate, type Language } from "./i18n";
import "./styles.css";

const root = document.querySelector<HTMLDivElement>("#app");
if (!root) throw new Error("App root was not found.");
const telegram = window.Telegram?.WebApp;
telegram?.ready();
telegram?.expand();
telegram?.setHeaderColor?.("#111827");
telegram?.setBackgroundColor?.("#0b1220");

let language: Language = normalizeLanguage(telegram?.initDataUnsafe?.user?.language_code);
const languageOptions = [
  ["fa", "فارسی"], ["en", "English"], ["tr", "Türkçe"],
  ["ar", "العربية"], ["de", "Deutsch"], ["ru", "Русский"],
] as const;

function render(status: string, accountName = ""): void {
  document.documentElement.lang = language;
  document.documentElement.dir = language === "fa" || language === "ar" ? "rtl" : "ltr";
  root!.innerHTML = [
    '<main class="page">',
    '  <header class="topbar"><div class="brand"><span class="brand-mark">A</span><span>ARYASHOP</span></div>',
    '    <label class="language-control"><span data-i18n="language"></span><select id="language-select" aria-label="Language"></select></label></header>',
    '  <section class="hero"><p class="eyebrow" data-i18n="eyebrow"></p><h1 data-i18n="title"></h1><p class="subtitle" data-i18n="subtitle"></p>',
    '    <div class="auth-card"><span class="status-dot"></span><div><strong id="auth-status"></strong><small id="account-name"></small></div></div></section>',
    '  <section class="feature-grid">',
    '    <article class="feature-card"><span class="feature-icon">⌕</span><h2 data-i18n="discover"></h2><p data-i18n="discoverText"></p></article>',
    '    <article class="feature-card"><span class="feature-icon">♡</span><h2 data-i18n="favorites"></h2><p data-i18n="favoritesText"></p></article>',
    '    <article class="feature-card"><span class="feature-icon">◎</span><h2 data-i18n="profile"></h2><p data-i18n="profileText"></p></article>',
    '  </section><footer>ARYASHOP <span>·</span> Telegram Mini App</footer></main>',
  ].join("");
  root!.querySelectorAll<HTMLElement>("[data-i18n]").forEach((element) => {
    const key = element.dataset.i18n;
    if (key) element.textContent = translate(language, key);
  });
  const select = root!.querySelector<HTMLSelectElement>("#language-select");
  if (select) {
    select.innerHTML = languageOptions.map(([code, label]) => '<option value="' + code + '">' + label + "</option>").join("");
    select.value = language;
    select.addEventListener("change", () => {
      language = normalizeLanguage(select.value);
      render(status, accountName);
    });
  }
  const statusElement = root!.querySelector<HTMLElement>("#auth-status");
  const accountElement = root!.querySelector<HTMLElement>("#account-name");
  if (statusElement) statusElement.textContent = status;
  if (accountElement) accountElement.textContent = accountName;
}

render(translate(language, "loading"));
async function start(): Promise<void> {
  const initData = telegram?.initData;
  if (!initData) {
    render(translate(language, "openTelegram"));
    return;
  }
  try {
    const session = await authenticate(initData);
    const profile = await getProfile(session.token);
    const name = session.user.first_name || profile.username || String(profile.id);
    render(translate(language, "authenticated"), name + (profile.username ? " · @" + profile.username : ""));
  } catch {
    render(translate(language, "openTelegram"));
  }
}
void start();
