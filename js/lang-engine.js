/* ENTIU GLOBAL 4.2 — Central ENTIU GLOBAL LANGUAGE ENGINE (34 Locales, Lazy JSON, Plural, Interpolation, RTL, Zero Silent Fallback) */
(function (global) {
  "use strict";

  const VERSION = "4.2.0";
  const DICTIONARY_REVISION = "4.2-guides1";
  const CACHE_PREFIX = "entiu_dict_" + DICTIONARY_REVISION + "_";
  const OVERRIDE_PREFIX = "entiu_dict_override_v42_";
  const memCache = Object.create(null);
  const listeners = [];
  let activeLocale = "en-gb";
  let activeDict = null;
  let loadSeq = 0;

  global.__ENTIU_MISSING_KEYS__ = [];

  const LOCALE_META = {
    "en-us": { bcp47: "en-US", dir: "ltr", fontUrl: "" },
    "en-gb": { bcp47: "en-GB", dir: "ltr", fontUrl: "" },
    "pl":    { bcp47: "pl-PL", dir: "ltr", fontUrl: "" },
    "de":    { bcp47: "de-DE", dir: "ltr", fontUrl: "" },
    "fr-fr": { bcp47: "fr-FR", dir: "ltr", fontUrl: "" },
    "es-es": { bcp47: "es-ES", dir: "ltr", fontUrl: "" },
    "es-mx": { bcp47: "es-MX", dir: "ltr", fontUrl: "" },
    "it":    { bcp47: "it-IT", dir: "ltr", fontUrl: "" },
    "pt-pt": { bcp47: "pt-PT", dir: "ltr", fontUrl: "" },
    "pt-br": { bcp47: "pt-BR", dir: "ltr", fontUrl: "" },
    "nl":    { bcp47: "nl-NL", dir: "ltr", fontUrl: "" },
    "fr-ca": { bcp47: "fr-CA", dir: "ltr", fontUrl: "" },
    "cs":    { bcp47: "cs-CZ", dir: "ltr", fontUrl: "" },
    "sk":    { bcp47: "sk-SK", dir: "ltr", fontUrl: "" },
    "ro":    { bcp47: "ro-RO", dir: "ltr", fontUrl: "" },
    "hu":    { bcp47: "hu-HU", dir: "ltr", fontUrl: "" },
    "sv":    { bcp47: "sv-SE", dir: "ltr", fontUrl: "" },
    "nb":    { bcp47: "nb-NO", dir: "ltr", fontUrl: "" },
    "da":    { bcp47: "da-DK", dir: "ltr", fontUrl: "" },
    "fi":    { bcp47: "fi-FI", dir: "ltr", fontUrl: "" },
    "el":    { bcp47: "el-GR", dir: "ltr", fontUrl: "https://fonts.googleapis.com/css2?family=Noto+Sans:wght@400;600;700;800&display=swap" },
    "tr":    { bcp47: "tr-TR", dir: "ltr", fontUrl: "" },
    "uk":    { bcp47: "uk-UA", dir: "ltr", fontUrl: "https://fonts.googleapis.com/css2?family=Noto+Sans:wght@400;600;700;800&display=swap" },
    "ru":    { bcp47: "ru-RU", dir: "ltr", fontUrl: "https://fonts.googleapis.com/css2?family=Noto+Sans:wght@400;600;700;800&display=swap" },
    "ar":    { bcp47: "ar-AE", dir: "rtl", fontUrl: "https://fonts.googleapis.com/css2?family=Noto+Sans+Arabic:wght@400;600;700;800&display=swap" },
    "he":    { bcp47: "he-IL", dir: "rtl", fontUrl: "https://fonts.googleapis.com/css2?family=Noto+Sans+Hebrew:wght@400;600;700;800&display=swap" },
    "hi":    { bcp47: "hi-IN", dir: "ltr", fontUrl: "https://fonts.googleapis.com/css2?family=Noto+Sans+Devanagari:wght@400;600;700;800&display=swap" },
    "zh-cn": { bcp47: "zh-CN", dir: "ltr", fontUrl: "https://fonts.googleapis.com/css2?family=Noto+Sans+SC:wght@400;600;700;800&display=swap" },
    "zh-tw": { bcp47: "zh-TW", dir: "ltr", fontUrl: "https://fonts.googleapis.com/css2?family=Noto+Sans+TC:wght@400;600;700;800&display=swap" },
    "ja":    { bcp47: "ja-JP", dir: "ltr", fontUrl: "https://fonts.googleapis.com/css2?family=Noto+Sans+JP:wght@400;600;700;800&display=swap" },
    "ko":    { bcp47: "ko-KR", dir: "ltr", fontUrl: "https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@400;600;700;800&display=swap" },
    "id":    { bcp47: "id-ID", dir: "ltr", fontUrl: "" },
    "vi":    { bcp47: "vi-VN", dir: "ltr", fontUrl: "" },
    "th":    { bcp47: "th-TH", dir: "ltr", fontUrl: "https://fonts.googleapis.com/css2?family=Noto+Sans+Thai:wght@400;600;700;800&display=swap" }
  };

  const ALIASES = {
    "en": "en-gb", "en-au": "en-gb", "en-ca": "en-us",
    "fr": "fr-fr", "es": "es-es", "pt": "pt-pt",
    "zh": "zh-cn", "zh-hans": "zh-cn", "zh-hant": "zh-tw",
    "no": "nb", "jp": "ja", "ua": "uk", "iw": "he"
  };

  function normalizeLocale(code) {
    const clean = String(code || "").trim().toLowerCase().replace(/_/g, "-");
    if (LOCALE_META[clean]) return clean;
    if (ALIASES[clean]) return ALIASES[clean];
    const base = clean.split("-")[0];
    if (LOCALE_META[base]) return base;
    if (ALIASES[base]) return ALIASES[base];
    return "en-gb";
  }

  function resolveRootPrefix() {
    const scripts = document.getElementsByTagName("script");
    for (let i = 0; i < scripts.length; i++) {
      const src = scripts[i].getAttribute("src") || "";
      const idx = src.indexOf("js/lang-engine.js");
      if (idx !== -1) {
        return src.slice(0, idx);
      }
    }
    const p = (global.location && global.location.pathname) || "/";
    if (/^\/(products|blog|legal|guides|uk-trades|en-us|en-gb|pl|de|fr-fr|fr-ca|fr|es-es|es-mx|es|it|pt-pt|pt-br|nl|cs|sk|ro|hu|sv|nb|da|fi|el|tr|uk|ru|ar|he|hi|zh-cn|zh-tw|ja|ko|id|vi|th)\//.test(p)) {
      return "../";
    }
    return "";
  }

  function ensureScriptFont(meta) {
    if (!meta || !meta.fontUrl) return;
    const id = "entiu-script-font";
    let link = document.getElementById(id);
    if (!link) {
      link = document.createElement("link");
      link.id = id;
      link.rel = "stylesheet";
      document.head.appendChild(link);
    }
    if (link.href !== meta.fontUrl) link.href = meta.fontUrl;
  }

  function ensureRtlStylesheet(isRtl) {
    const id = "entiu-rtl-css";
    let link = document.getElementById(id);
    if (isRtl) {
      if (!link) {
        link = document.createElement("link");
        link.id = id;
        link.rel = "stylesheet";
        link.href = resolveRootPrefix() + "css/rtl.css?v=" + VERSION;
        document.head.appendChild(link);
      }
    } else if (link) {
      link.remove();
    }
  }

  function getLocalOverrides(locale) {
    try {
      const raw = localStorage.getItem(OVERRIDE_PREFIX + locale);
      const parsed = raw ? JSON.parse(raw) : null;
      return parsed && typeof parsed === "object" ? parsed : null;
    } catch {
      return null;
    }
  }

  async function fetchDictionary(locale) {
    const code = normalizeLocale(locale);
    if (memCache[code]) {
      const ov = getLocalOverrides(code);
      return ov ? Object.assign({}, memCache[code], ov) : memCache[code];
    }
    try {
      const cached = sessionStorage.getItem(CACHE_PREFIX + code);
      if (cached) {
        const parsed = JSON.parse(cached);
        if (parsed && parsed._meta && parsed._meta.version === VERSION) {
          memCache[code] = parsed;
          const ov = getLocalOverrides(code);
          return ov ? Object.assign({}, parsed, ov) : parsed;
        }
      }
    } catch {}

    const url = resolveRootPrefix() + "locales/" + code + ".json?v=" + DICTIONARY_REVISION;
    const res = await fetch(url, { cache: "default" });
    if (!res.ok) throw new Error("Failed to load locale dictionary: " + code + " (HTTP " + res.status + ")");
    const data = await res.json();
    memCache[code] = data;
    try { sessionStorage.setItem(CACHE_PREFIX + code, JSON.stringify(data)); } catch {}
    const ov = getLocalOverrides(code);
    return ov ? Object.assign({}, data, ov) : data;
  }

  // Common purchase and recovery messages. Explicitly translated, never generated at runtime.
  const COMMON_KEYS=["checkout_email_required","checkout_legacy_unavailable","checkout_unavailable","auth_password_min","auth_reset_token","auth_new_password","auth_confirm_new_password","auth_reset_intro"];
  const COMMON_MESSAGES={
  "en": [
    "Enter a valid email address.",
    "This archived template is not available for purchase.",
    "Checkout is temporarily unavailable. Your cart is saved.",
    "At least 8 characters",
    "Reset token",
    "New password",
    "Confirm new password",
    "Enter your reset token and new password."
  ],
  "pl": [
    "Podaj poprawny adres e-mail.",
    "Ten archiwalny projekt nie jest dostępny w sprzedaży.",
    "Płatność jest chwilowo niedostępna. Koszyk został zachowany.",
    "Co najmniej 8 znaków",
    "Token resetowania hasła",
    "Nowe hasło",
    "Zatwierdź nowe hasło",
    "Wprowadź token resetowania i nowe hasło."
  ],
  "de": [
    "Geben Sie eine gültige E-Mail-Adresse ein.",
    "Diese archivierte Vorlage ist nicht mehr erhältlich.",
    "Die Zahlung ist vorübergehend nicht verfügbar. Ihr Warenkorb bleibt gespeichert.",
    "Mindestens 8 Zeichen",
    "Token zum Zurücksetzen",
    "Neues Passwort",
    "Neues Passwort bestätigen",
    "Geben Sie den Token und Ihr neues Passwort ein."
  ],
  "es": [
    "Introduce una dirección de correo electrónico válida.",
    "Esta plantilla archivada no está disponible para la compra.",
    "El pago no está disponible temporalmente. Tu cesta se ha guardado.",
    "Al menos 8 caracteres",
    "Código de restablecimiento",
    "Nueva contraseña",
    "Confirmar nueva contraseña",
    "Introduce el código de restablecimiento y tu nueva contraseña."
  ],
  "fr": [
    "Saisissez une adresse e-mail valide.",
    "Ce modèle archivé n’est plus disponible à l’achat.",
    "Le paiement est temporairement indisponible. Votre panier est enregistré.",
    "Au moins 8 caractères",
    "Jeton de réinitialisation",
    "Nouveau mot de passe",
    "Confirmer le nouveau mot de passe",
    "Saisissez votre jeton de réinitialisation et votre nouveau mot de passe."
  ],
  "it": [
    "Inserisci un indirizzo email valido.",
    "Questo modello archiviato non è disponibile per l’acquisto.",
    "Il pagamento è temporaneamente non disponibile. Il carrello è stato salvato.",
    "Almeno 8 caratteri",
    "Codice di ripristino",
    "Nuova password",
    "Conferma la nuova password",
    "Inserisci il codice di ripristino e la nuova password."
  ],
  "pt": [
    "Introduza um endereço de e-mail válido.",
    "Este modelo arquivado não está disponível para compra.",
    "O pagamento está temporariamente indisponível. O carrinho foi guardado.",
    "Pelo menos 8 caracteres",
    "Código de redefinição",
    "Nova palavra-passe",
    "Confirmar nova palavra-passe",
    "Introduza o código de redefinição e a nova palavra-passe."
  ],
  "pt-br": [
    "Informe um endereço de e-mail válido.",
    "Este modelo arquivado não está disponível para compra.",
    "O pagamento está temporariamente indisponível. Seu carrinho foi salvo.",
    "Pelo menos 8 caracteres",
    "Código de redefinição",
    "Nova senha",
    "Confirmar nova senha",
    "Informe o código de redefinição e a nova senha."
  ],
  "nl": [
    "Voer een geldig e-mailadres in.",
    "Deze gearchiveerde template is niet beschikbaar voor aankoop.",
    "Betalen is tijdelijk niet mogelijk. Je winkelwagen is opgeslagen.",
    "Minstens 8 tekens",
    "Resetcode",
    "Nieuw wachtwoord",
    "Nieuw wachtwoord bevestigen",
    "Voer je resetcode en nieuwe wachtwoord in."
  ],
  "cs": [
    "Zadejte platnou e-mailovou adresu.",
    "Tuto archivovanou šablonu nelze zakoupit.",
    "Platba je dočasně nedostupná. Košík je uložen.",
    "Alespoň 8 znaků",
    "Kód pro obnovení hesla",
    "Nové heslo",
    "Potvrdit nové heslo",
    "Zadejte kód pro obnovení a nové heslo."
  ],
  "sk": [
    "Zadajte platnú e-mailovú adresu.",
    "Túto archivovanú šablónu nie je možné zakúpiť.",
    "Platba je dočasne nedostupná. Košík je uložený.",
    "Aspoň 8 znakov",
    "Kód na obnovenie hesla",
    "Nové heslo",
    "Potvrdiť nové heslo",
    "Zadajte kód na obnovenie a nové heslo."
  ],
  "ro": [
    "Introduceți o adresă de e-mail validă.",
    "Acest șablon arhivat nu mai este disponibil pentru cumpărare.",
    "Plata este temporar indisponibilă. Coșul a fost salvat.",
    "Cel puțin 8 caractere",
    "Cod de resetare",
    "Parolă nouă",
    "Confirmați parola nouă",
    "Introduceți codul de resetare și parola nouă."
  ],
  "hu": [
    "Adjon meg érvényes e-mail-címet.",
    "Ez az archivált sablon nem vásárolható meg.",
    "A fizetés átmenetileg nem érhető el. A kosár mentve van.",
    "Legalább 8 karakter",
    "Visszaállítási kód",
    "Új jelszó",
    "Új jelszó megerősítése",
    "Adja meg a visszaállítási kódot és az új jelszót."
  ],
  "sv": [
    "Ange en giltig e-postadress.",
    "Den arkiverade mallen går inte att köpa.",
    "Betalning är tillfälligt otillgänglig. Din varukorg har sparats.",
    "Minst 8 tecken",
    "Återställningskod",
    "Nytt lösenord",
    "Bekräfta nytt lösenord",
    "Ange återställningskoden och ditt nya lösenord."
  ],
  "nb": [
    "Oppgi en gyldig e-postadresse.",
    "Denne arkiverte malen kan ikke kjøpes.",
    "Betaling er midlertidig utilgjengelig. Handlekurven er lagret.",
    "Minst 8 tegn",
    "Tilbakestillingskode",
    "Nytt passord",
    "Bekreft nytt passord",
    "Oppgi tilbakestillingskoden og det nye passordet."
  ],
  "da": [
    "Indtast en gyldig e-mailadresse.",
    "Denne arkiverede skabelon kan ikke købes.",
    "Betaling er midlertidigt utilgængelig. Din kurv er gemt.",
    "Mindst 8 tegn",
    "Nulstillingskode",
    "Ny adgangskode",
    "Bekræft ny adgangskode",
    "Indtast nulstillingskoden og din nye adgangskode."
  ],
  "fi": [
    "Anna kelvollinen sähköpostiosoite.",
    "Tämä arkistoitu sivupohja ei ole ostettavissa.",
    "Maksaminen ei ole tilapäisesti käytettävissä. Ostoskorisi on tallennettu.",
    "Vähintään 8 merkkiä",
    "Palautuskoodi",
    "Uusi salasana",
    "Vahvista uusi salasana",
    "Anna palautuskoodi ja uusi salasanasi."
  ],
  "el": [
    "Εισαγάγετε έγκυρη διεύθυνση email.",
    "Αυτό το αρχειοθετημένο πρότυπο δεν διατίθεται για αγορά.",
    "Η πληρωμή δεν είναι προσωρινά διαθέσιμη. Το καλάθι σας έχει αποθηκευτεί.",
    "Τουλάχιστον 8 χαρακτήρες",
    "Κωδικός επαναφοράς",
    "Νέος κωδικός πρόσβασης",
    "Επιβεβαίωση νέου κωδικού",
    "Εισαγάγετε τον κωδικό επαναφοράς και τον νέο κωδικό πρόσβασης."
  ],
  "tr": [
    "Geçerli bir e-posta adresi girin.",
    "Bu arşivlenmiş şablon satın alınamaz.",
    "Ödeme geçici olarak kullanılamıyor. Sepetiniz kaydedildi.",
    "En az 8 karakter",
    "Sıfırlama kodu",
    "Yeni parola",
    "Yeni parolayı onayla",
    "Sıfırlama kodunu ve yeni parolanızı girin."
  ],
  "uk": [
    "Введіть дійсну адресу електронної пошти.",
    "Цей архівний шаблон недоступний для придбання.",
    "Оплата тимчасово недоступна. Ваш кошик збережено.",
    "Щонайменше 8 символів",
    "Код скидання пароля",
    "Новий пароль",
    "Підтвердити новий пароль",
    "Введіть код скидання та новий пароль."
  ],
  "ru": [
    "Введите действительный адрес электронной почты.",
    "Этот архивный шаблон недоступен для покупки.",
    "Оплата временно недоступна. Ваша корзина сохранена.",
    "Не менее 8 символов",
    "Код сброса пароля",
    "Новый пароль",
    "Подтвердить новый пароль",
    "Введите код сброса и новый пароль."
  ],
  "ar": [
    "أدخل عنوان بريد إلكتروني صالحًا.",
    "هذا القالب المؤرشف غير متاح للشراء.",
    "الدفع غير متاح مؤقتًا. تم حفظ سلة التسوق.",
    "ثمانية أحرف على الأقل",
    "رمز إعادة التعيين",
    "كلمة المرور الجديدة",
    "تأكيد كلمة المرور الجديدة",
    "أدخل رمز إعادة التعيين وكلمة المرور الجديدة."
  ],
  "he": [
    "הזינו כתובת דוא״ל תקינה.",
    "תבנית זו הועברה לארכיון ואינה זמינה לרכישה.",
    "התשלום אינו זמין זמנית. סל הקניות נשמר.",
    "לפחות 8 תווים",
    "קוד איפוס",
    "סיסמה חדשה",
    "אישור הסיסמה החדשה",
    "הזינו את קוד האיפוס ואת הסיסמה החדשה."
  ],
  "hi": [
    "मान्य ईमेल पता दर्ज करें।",
    "यह संग्रहीत टेम्पलेट खरीदने के लिए उपलब्ध नहीं है।",
    "भुगतान अस्थायी रूप से उपलब्ध नहीं है। आपका कार्ट सहेज लिया गया है।",
    "कम से कम 8 वर्ण",
    "रीसेट कोड",
    "नया पासवर्ड",
    "नए पासवर्ड की पुष्टि करें",
    "रीसेट कोड और नया पासवर्ड दर्ज करें।"
  ],
  "zh-cn": [
    "请输入有效的电子邮箱地址。",
    "此已归档模板不可购买。",
    "暂时无法付款。购物车已保存。",
    "至少 8 个字符",
    "重置令牌",
    "新密码",
    "确认新密码",
    "请输入重置令牌和新密码。"
  ],
  "zh-tw": [
    "請輸入有效的電子郵件地址。",
    "此封存範本無法購買。",
    "暫時無法付款。購物車已儲存。",
    "至少 8 個字元",
    "重設權杖",
    "新密碼",
    "確認新密碼",
    "請輸入重設權杖和新密碼。"
  ],
  "ja": [
    "有効なメールアドレスを入力してください。",
    "このアーカイブ済みテンプレートは購入できません。",
    "一時的に決済をご利用いただけません。カートは保存されています。",
    "8文字以上",
    "リセットトークン",
    "新しいパスワード",
    "新しいパスワードを確定",
    "リセットトークンと新しいパスワードを入力してください。"
  ],
  "ko": [
    "유효한 이메일 주소를 입력하세요.",
    "보관 처리된 이 템플릿은 구매할 수 없습니다.",
    "일시적으로 결제할 수 없습니다. 장바구니는 저장되었습니다.",
    "8자 이상",
    "재설정 토큰",
    "새 비밀번호",
    "새 비밀번호 확인",
    "재설정 토큰과 새 비밀번호를 입력하세요."
  ],
  "id": [
    "Masukkan alamat email yang valid.",
    "Templat yang diarsipkan ini tidak tersedia untuk dibeli.",
    "Pembayaran sementara tidak tersedia. Keranjang Anda telah disimpan.",
    "Minimal 8 karakter",
    "Token pengaturan ulang",
    "Kata sandi baru",
    "Konfirmasi kata sandi baru",
    "Masukkan token pengaturan ulang dan kata sandi baru."
  ],
  "vi": [
    "Nhập địa chỉ email hợp lệ.",
    "Mẫu đã lưu trữ này không còn được bán.",
    "Thanh toán tạm thời không khả dụng. Giỏ hàng đã được lưu.",
    "Ít nhất 8 ký tự",
    "Mã đặt lại",
    "Mật khẩu mới",
    "Xác nhận mật khẩu mới",
    "Nhập mã đặt lại và mật khẩu mới."
  ],
  "th": [
    "กรอกที่อยู่อีเมลที่ถูกต้อง",
    "เทมเพลตที่เก็บถาวรนี้ไม่สามารถซื้อได้",
    "ไม่สามารถชำระเงินได้ชั่วคราว ตะกร้าของคุณได้รับการบันทึกแล้ว",
    "อย่างน้อย 8 ตัวอักษร",
    "รหัสรีเซ็ต",
    "รหัสผ่านใหม่",
    "ยืนยันรหัสผ่านใหม่",
    "กรอกรหัสรีเซ็ตและรหัสผ่านใหม่"
  ]
};
  function commonMessages(code){
    const row=COMMON_MESSAGES[code]||COMMON_MESSAGES[code.split("-")[0]]||COMMON_MESSAGES.en;
    return Object.fromEntries(COMMON_KEYS.map((key,i)=>[key,row[i]]));
  }
  function markPortalControls(scope){
    if(!scope.querySelector || !scope.querySelector("#authGateView"))return;
    const attr=(selector,key,kind)=>{const e=scope.querySelector(selector);if(e)e.setAttribute(kind,key);};
    attr("#regName","auth_full_name","data-t-placeholder");
    attr("#regPassword","auth_password_min","data-t-placeholder");
    attr("#resetTokenInput","auth_reset_token","data-t-placeholder");
    attr("#resetNewPassword","auth_new_password","data-t-placeholder");
    attr("#completeResetForm > div:first-child","auth_reset_intro","data-t");
    attr("#completeResetForm button[type=submit]","auth_confirm_new_password","data-t");
    // Infrastructure diagnostics belong in the admin panel, not the customer portal.
    const notice=scope.querySelector("#apiNotice");if(notice)notice.hidden=true;
  }
  function interpolate(str, vars) {
    if (!vars || typeof str !== "string") return str;
    return str.replace(/\{([a-zA-Z0-9_]+)\}/g, function (m, k) {
      return vars[k] !== undefined && vars[k] !== null ? String(vars[k]) : m;
    });
  }

  function getPriceVars() {
    const GM = global.EntiuGlobalMatrix;
    const ccy = GM && GM.getPrefs ? GM.getPrefs().currency : "GBP";
    const zip = GM && GM.convertFromGbp ? GM.convertFromGbp(15, ccy).formatted : "£15";
    const turnkey = GM && GM.convertFromGbp ? GM.convertFromGbp(60, ccy).formatted : "£60";
    return { zip, turnkey, currency: ccy, count: 60 };
  }

  function t(key, vars) {
    const dict = activeDict;
    if (!dict || typeof dict[key] !== "string" || !dict[key].trim()) {
      if (dict && !global.__ENTIU_MISSING_KEYS__.includes(activeLocale + ":" + key)) {
        global.__ENTIU_MISSING_KEYS__.push(activeLocale + ":" + key);
      }
      return "[" + key + "]";
    }
    const merged = Object.assign(getPriceVars(), vars || {});
    return interpolate(dict[key], merged);
  }

  function formatDate(dateVal, opts) {
    const meta = LOCALE_META[activeLocale] || LOCALE_META["en-gb"];
    try {
      return new Intl.DateTimeFormat(meta.bcp47, opts || { year: "numeric", month: "short", day: "numeric" }).format(new Date(dateVal));
    } catch {
      return String(dateVal);
    }
  }

  function formatNumber(num, opts) {
    const meta = LOCALE_META[activeLocale] || LOCALE_META["en-gb"];
    try {
      return new Intl.NumberFormat(meta.bcp47, opts).format(Number(num));
    } catch {
      return String(num);
    }
  }

  function pluralRule(count) {
    const meta = LOCALE_META[activeLocale] || LOCALE_META["en-gb"];
    try {
      return new Intl.PluralRules(meta.bcp47).select(Number(count));
    } catch {
      return Number(count) === 1 ? "one" : "other";
    }
  }

  function applyDom(root) {
    if (!activeDict) return;
    const scope = root || document;
    if (!scope || !scope.querySelectorAll) return;

    markPortalControls(scope);
    scope.querySelectorAll("[data-t]").forEach(function (el) {
      const key = el.getAttribute("data-t");
      if (!key) return;
      let vars = {};
      const rawVars = el.getAttribute("data-t-vars");
      if (rawVars) {
        try { vars = JSON.parse(rawVars); } catch {}
      }
      const priceGbp = el.getAttribute("data-t-price-gbp");
      if (priceGbp && global.EntiuGlobalMatrix) {
        vars.price = global.EntiuGlobalMatrix.convertFromGbp(parseFloat(priceGbp)).formatted;
      }
      const val = t(key, vars);
      if (val && val !== "[" + key + "]") {
        el.textContent = val;
      }
    });

    scope.querySelectorAll("[data-t-placeholder]").forEach(function (el) {
      const key = el.getAttribute("data-t-placeholder");
      const val = t(key);
      if (val && val !== "[" + key + "]") el.setAttribute("placeholder", val);
    });

    scope.querySelectorAll("[data-t-aria]").forEach(function (el) {
      const key = el.getAttribute("data-t-aria");
      const val = t(key);
      if (val && val !== "[" + key + "]") el.setAttribute("aria-label", val);
    });

    scope.querySelectorAll("[data-t-title]").forEach(function (el) {
      const key = el.getAttribute("data-t-title");
      const val = t(key);
      if (val && val !== "[" + key + "]") el.setAttribute("title", val);
    });

    // Propagate active locale cleanly across internal links without overriding explicit regional hubs
    scope.querySelectorAll("a[data-preserve-lang]").forEach(function (a) {
      const href = a.getAttribute("href");
      if (!href || href.startsWith("#") || href.startsWith("mailto:") || href.startsWith("http")) return;
      try {
        const u = global.EntiuGlobalMatrix?.regionalUrl ? global.EntiuGlobalMatrix.regionalUrl(href,activeLocale) : new URL(href,document.baseURI || global.location.href);
        if(!global.EntiuGlobalMatrix?.regionalUrl)u.searchParams.set("lang",activeLocale);
        a.setAttribute("href", u.pathname + u.search + u.hash);
      } catch {}
    });
  }

  async function setLocale(code, options) {
    const seq = ++loadSeq;
    const norm = normalizeLocale(code);
    const meta = LOCALE_META[norm] || LOCALE_META["en-gb"];
    const dict = await fetchDictionary(norm);
    if (seq !== loadSeq) return dict;

    activeLocale = norm;
    activeDict = Object.assign({},dict,commonMessages(norm));
    document.documentElement.removeAttribute("data-locale-error");
    document.documentElement.lang = meta.bcp47;
    document.documentElement.setAttribute("data-locale", norm);
    document.documentElement.dir = meta.dir;
    ensureScriptFont(meta);
    ensureRtlStylesheet(meta.dir === "rtl");

    applyDom(document);

    // Notify listeners & dynamic UI components (Cart, Consent, Portal, Marketplace)
    const detail = { locale: norm, bcp47: meta.bcp47, dir: meta.dir, dict };
    listeners.forEach(fn => { try { fn(detail); } catch (_) {} });
    global.dispatchEvent(new CustomEvent("entiu:lang", { detail }));
    return dict;
  }

  function detectInitialLocale() {
    // Priority 1: Explicit regional path; legacy query is only a fallback.
    try {
      const m = (global.location.pathname || "").match(/^\/([a-z]{2}(?:-[a-z]{2})?)(?:\/|$)/i);
      if (m && (LOCALE_META[m[1].toLowerCase()] || ALIASES[m[1].toLowerCase()])) {
        return normalizeLocale(m[1]);
      }
    } catch {}
    // Priority 2: Explicit URL ?lang= parameter
    try {
      const urlLang = new URLSearchParams(global.location.search).get("lang");
      if (urlLang) {
        const key = String(urlLang).toLowerCase().replace(/_/g, "-");
        if (LOCALE_META[key] || ALIASES[key]) return normalizeLocale(key);
      }
    } catch {}
    // Priority 3: User saved preference in localStorage
    try {
      const raw = JSON.parse(localStorage.getItem("entiu_global_prefs_v4") || "null");
      if (raw && raw.locale) return normalizeLocale(raw.locale);
    } catch {}
    // Priority 4: Browser navigator.languages
    try {
      const navList = navigator.languages || (navigator.language ? [navigator.language] : []);
      for (let i = 0; i < navList.length; i++) {
        const cand = String(navList[i] || "").toLowerCase();
        if (LOCALE_META[cand]) return cand;
        if (ALIASES[cand]) return ALIASES[cand];
        const base = cand.split("-")[0];
        if (LOCALE_META[base]) return base;
        if (ALIASES[base]) return ALIASES[base];
      }
    } catch {}
    // Priority 5: Default
    return "en-gb";
  }

  function onChange(fn) {
    if (typeof fn === "function") listeners.push(fn);
  }

  function setLocalOverride(locale, key, value) {
    const code = normalizeLocale(locale);
    const cur = getLocalOverrides(code) || {};
    cur[key] = value;
    try { localStorage.setItem(OVERRIDE_PREFIX + code, JSON.stringify(cur)); } catch {}
    if (code === activeLocale && activeDict) {
      activeDict[key] = value;
      applyDom(document);
    }
  }

  global.EntiuLang = {
    VERSION,
    LOCALE_META,
    normalizeLocale,
    detectInitialLocale,
    setLocale,
    fetchDictionary,
    applyDom,
    t,
    formatDate,
    formatNumber,
    pluralRule,
    onChange,
    setLocalOverride,
    getLocale: () => activeLocale,
    getDir: () => (LOCALE_META[activeLocale] ? LOCALE_META[activeLocale].dir : "ltr"),
    getDict: () => activeDict,
    isReady: () => Boolean(activeDict)
  };

  // Re-apply interpolated price strings whenever currency changes independently
  global.addEventListener("entiu:prefs", function () {
    if (activeDict) applyDom(document);
  });

  function boot() {
    const initial = detectInitialLocale();
    setLocale(initial).catch(function (err) {
      console.error("[EntiuLang] Failed to initialize locale:", initial, err);
    });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", boot);
  } else {
    boot();
  }
})(window);
