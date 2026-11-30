export const supportedLanguages = ["fa", "en", "tr", "ar", "de", "ru"] as const;
export type Language = (typeof supportedLanguages)[number];

const messages: Record<Language, Record<string, string>> = {
  fa: {
    eyebrow: "بازار آگهی‌های هوشمند", title: "آریاشاپ، ساده‌تر و سریع‌تر",
    subtitle: "برای خریدوفروش و پیدا کردن آگهی‌های موردنظرت آماده شو.", language: "زبان",
    loading: "در حال بررسی ورود امن…", openTelegram: "برای ورود امن، این صفحه را از داخل تلگرام باز کن.",
    authenticated: "ورود امن انجام شد", discover: "کشف آگهی‌ها",
    discoverText: "جست‌وجو و دسته‌بندی آگهی‌ها در مرحله بعد اضافه می‌شود.",
    favorites: "علاقه‌مندی‌ها", favoritesText: "آگهی‌های ذخیره‌شده در مرحله بعد در دسترس خواهند بود.",
    profile: "پروفایل فروشنده", profileText: "پروفایل فروشندگان به‌زودی اضافه می‌شود.",
  },
  en: {
    eyebrow: "SMART CLASSIFIEDS", title: "Aryashop, made simpler",
    subtitle: "Discover listings and manage your marketplace activity.", language: "Language",
    loading: "Verifying your secure Telegram sign-in…", openTelegram: "Open this page inside Telegram to sign in securely.",
    authenticated: "Secure sign-in complete", discover: "Explore listings",
    discoverText: "Listing search and categories are coming in the next stage.",
    favorites: "Favorites", favoritesText: "Saved listings will be available in the next stage.",
    profile: "Seller profile", profileText: "Seller profiles are coming soon.",
  },
  tr: {
    eyebrow: "AKILLI İLAN PAZARI", title: "Aryashop, artık daha kolay",
    subtitle: "İlanları keşfetmeye ve pazar etkinliğini yönetmeye hazır ol.", language: "Dil",
    loading: "Güvenli Telegram girişi doğrulanıyor…", openTelegram: "Güvenli giriş için bu sayfayı Telegram içinden aç.",
    authenticated: "Güvenli giriş tamamlandı", discover: "İlanları keşfet",
    discoverText: "İlan arama ve kategoriler sonraki aşamada eklenecek.",
    favorites: "Favoriler", favoritesText: "Kaydedilen ilanlar sonraki aşamada kullanılabilecek.",
    profile: "Satıcı profili", profileText: "Satıcı profilleri yakında eklenecek.",
  },
  ar: {
    eyebrow: "سوق إعلانات ذكي", title: "Aryashop، أسهل وأسرع",
    subtitle: "استعد لاكتشاف الإعلانات وإدارة نشاطك في السوق.", language: "اللغة",
    loading: "جارٍ التحقق من تسجيل الدخول الآمن…", openTelegram: "افتح هذه الصفحة من داخل تيليجرام لتسجيل الدخول بأمان.",
    authenticated: "اكتمل تسجيل الدخول الآمن", discover: "استكشف الإعلانات",
    discoverText: "ستتوفر ميزة البحث والتصنيفات في المرحلة التالية.",
    favorites: "المفضلة", favoritesText: "ستتوفر الإعلانات المحفوظة في المرحلة التالية.",
    profile: "ملف البائع", profileText: "ستتم إضافة ملفات البائعين قريباً.",
  },
  de: {
    eyebrow: "INTELLIGENTER MARKTPLATZ", title: "Aryashop, jetzt einfacher",
    subtitle: "Entdecke Anzeigen und verwalte deine Aktivitäten auf dem Marktplatz.", language: "Sprache",
    loading: "Sichere Telegram-Anmeldung wird geprüft…", openTelegram: "Öffne diese Seite in Telegram, um dich sicher anzumelden.",
    authenticated: "Sichere Anmeldung abgeschlossen", discover: "Anzeigen entdecken",
    discoverText: "Suche und Kategorien folgen in der nächsten Phase.",
    favorites: "Favoriten", favoritesText: "Gespeicherte Anzeigen folgen in der nächsten Phase.",
    profile: "Verkäuferprofil", profileText: "Verkäuferprofile werden bald ergänzt.",
  },
  ru: {
    eyebrow: "УМНАЯ ДОСКА ОБЪЯВЛЕНИЙ", title: "Aryashop — проще и удобнее",
    subtitle: "Находите объявления и управляйте своими действиями на площадке.", language: "Язык",
    loading: "Проверяем безопасный вход через Telegram…", openTelegram: "Откройте эту страницу внутри Telegram для безопасного входа.",
    authenticated: "Безопасный вход выполнен", discover: "Смотреть объявления",
    discoverText: "Поиск и категории появятся на следующем этапе.",
    favorites: "Избранное", favoritesText: "Сохранённые объявления появятся на следующем этапе.",
    profile: "Профиль продавца", profileText: "Профили продавцов скоро появятся.",
  },
};

export function normalizeLanguage(value?: string): Language {
  const code = (value || "fa").toLowerCase().split("-")[0];
  return (supportedLanguages as readonly string[]).includes(code) ? (code as Language) : "fa";
}
export function translate(language: Language, key: string): string {
  return messages[language][key] || messages.en[key] || key;
}
