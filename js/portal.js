/* Entiu.store — 20-Language Client Portal, Login/Register & Newsletter -10% First-Order Promo */
(function (global) {
  "use strict";

  const ACCOUNTS_KEY = "entiu_accounts_v1";
  const SESSION_KEY = "entiu_session_v1";
  const PROMO_KEY = "entiu_promo_v1";
  const ORDERS_KEY = "entiu_orders_v1";
  const SAVED_KEY = "entiu_saved_v1";
  const VALID_CODES = ["WELCOME10", "NEWS10", "START10", "FIRST10"];

  // Native UI dictionary for ALL 20 regions (zero English leaks!)
  const I18N = {
    en: {
      btn_login: "Sign In", btn_portal: "Client Portal", badge_10: "-10%",
      modal_kicker: "CLIENT PORTAL · FIRST ORDER -10%", modal_title_auth: "Sign In or Create Account",
      modal_sub_auth: "Create a free account to track your 24h website launch, save designs & unlock -10% off your first order.",
      tab_login: "Sign In", tab_register: "Create Account (-10%)",
      f_name: "Your Name / Business", f_email: "Email Address", f_pass: "Password", f_city: "City (optional)",
      cb_news: "Subscribe to newsletter & unlock instant -10% code (WELCOME10)",
      btn_submit_login: "Sign In to Portal →", btn_submit_reg: "Create Account & Claim -10% →",
      err_fill: "Please enter a valid email and password (min 4 chars).",
      err_exists: "An account with this email already exists — please sign in.",
      err_wrong: "Incorrect email or password.",
      ok_reg: "✓ Account created! Your -10% first-order code WELCOME10 is now active in your cart.",
      welcome_hi: "Welcome back,", logout: "Sign Out",
      promo_box_t: "First-Order Promo Active (-10%)", promo_box_s: "Automatically applied in your cart on checkout.",
      promo_apply: "Apply to Cart", promo_applied: "✓ Active in Cart",
      sec_orders: "My Orders & Briefs", no_orders: "No orders submitted yet. Add a layout to your cart and submit your brief to track it here.",
      sec_saved: "Saved Designs", no_saved: "No saved designs yet. Click ♥ Save on any preview to bookmark it here.",
      sec_profile: "Saved Business Details (Auto-fills Cart)", btn_save_prof: "Save Details", prof_saved: "✓ Details saved & synced with cart",
      news_kicker: "FIRST-ORDER OFFER · -10% OFF",
      news_h2: "Get 10% off your first website launch",
      news_sub: "Join our newsletter for new layout drops, local SEO tips, and your instant -10% promo code (WELCOME10) applied automatically in your cart.",
      news_ph: "Enter your email address...", news_btn: "Unlock -10% Code →",
      news_ok: "✓ Code WELCOME10 unlocked & applied (-10% in cart)!",
      news_err: "Please enter a valid email address.",
      cart_promo_lbl: "Promo Code (-10% First Order)", cart_promo_ph: "WELCOME10", cart_promo_btn: "Apply",
      cart_promo_ok: "✓ -10% applied (WELCOME10)", cart_promo_bad: "Invalid code. Join newsletter for WELCOME10.",
      save_design: "Save", saved_design: "Saved"
    },
    pl: {
      btn_login: "Zaloguj się", btn_portal: "Panel Klienta", badge_10: "-10%",
      modal_kicker: "PANEL KLIENTA · PIERWSZY ZAKUP -10%", modal_title_auth: "Zaloguj się lub Załóż Konto",
      modal_sub_auth: "Załóż darmowe konto, aby śledzić wdrożenie strony 24h, zapisywać projekty i odebrać -10% na pierwsze zamówienie.",
      tab_login: "Logowanie", tab_register: "Rejestracja (-10%)",
      f_name: "Imię / Nazwa firmy", f_email: "Adres e-mail", f_pass: "Hasło", f_city: "Miasto (opcjonalnie)",
      cb_news: "Zapisz mnie do newslettera i aktywuj rabat -10% (WELCOME10)",
      btn_submit_login: "Zaloguj się do Panelu →", btn_submit_reg: "Załóż konto i odbierz -10% →",
      err_fill: "Wpisz poprawny adres e-mail i hasło (min. 4 znaki).",
      err_exists: "Konto z tym adresem e-mail już istnieje — zaloguj się.",
      err_wrong: "Nieprawidłowy adres e-mail lub hasło.",
      ok_reg: "✓ Konto utworzone! Twój rabat -10% (WELCOME10) został automatycznie aktywowany w koszyku.",
      welcome_hi: "Witaj,", logout: "Wyloguj się",
      promo_box_t: "Aktywna promocja na 1. zakup (-10%)", promo_box_s: "Rabat nalicza się automatycznie w Twoim koszyku.",
      promo_apply: "Zastosuj w koszyku", promo_applied: "✓ Aktywny w koszyku",
      sec_orders: "Moje zamówienia i briefy", no_orders: "Brak złożonych zamówień. Dodaj projekt do koszyka i wyślij brief, aby śledzić realizację.",
      sec_saved: "Zapisane projekty", no_saved: "Brak zapisanych projektów. Kliknij ♥ Zapisz w podglądzie, aby dodać projekt do ulubionych.",
      sec_profile: "Dane firmy (automatycznie uzupełniają koszyk)", btn_save_prof: "Zapisz dane", prof_saved: "✓ Zapisano i zsynchronizowano z koszykiem",
      news_kicker: "PROMOCJA NA START · RABAT -10%",
      news_h2: "Odbierz -10% na pierwszą stronę WWW",
      news_sub: "Zapisz się do newslettera, aby otrzymywać nowe szablony, porady SEO i natychmiastowy kod -10% (WELCOME10) naliczany od razu w koszyku.",
      news_ph: "Wpisz swój adres e-mail...", news_btn: "Odbierz kod -10% →",
      news_ok: "✓ Kod WELCOME10 odblokowany i aktywowany (-10% w koszyku)!",
      news_err: "Wpisz poprawny adres e-mail.",
      cart_promo_lbl: "Kod rabatowy (-10% na start)", cart_promo_ph: "WELCOME10", cart_promo_btn: "Zastosuj",
      cart_promo_ok: "✓ Naliczono -10% (WELCOME10)", cart_promo_bad: "Nieprawidłowy kod. Zapisz się na newsletter po WELCOME10.",
      save_design: "Zapisz", saved_design: "Zapisano"
    },
    de: {
      btn_login: "Anmelden", btn_portal: "Kundenportal", badge_10: "-10%",
      modal_kicker: "KUNDENPORTAL · ERSTBESTELLUNG -10%", modal_title_auth: "Anmelden oder Konto erstellen",
      modal_sub_auth: "Erstellen Sie ein kostenloses Konto, verfolgen Sie Ihren 24h-Launch und sichern Sie sich -10% auf die erste Bestellung.",
      tab_login: "Anmelden", tab_register: "Registrieren (-10%)",
      f_name: "Name / Firmenname", f_email: "E-Mail-Adresse", f_pass: "Passwort", f_city: "Stadt (optional)",
      cb_news: "Newsletter abonnieren & sofort -10% Code aktivieren (WELCOME10)",
      btn_submit_login: "Zum Portal anmelden →", btn_submit_reg: "Konto erstellen & -10% sichern →",
      err_fill: "Bitte gültige E-Mail und Passwort (mind. 4 Zeichen) eingeben.",
      err_exists: "Ein Konto mit dieser E-Mail existiert bereits — bitte anmelden.",
      err_wrong: "Ungültige E-Mail oder falsches Passwort.",
      ok_reg: "✓ Konto erstellt! Ihr -10% Rabattcode WELCOME10 ist im Warenkorb aktiv.",
      welcome_hi: "Willkommen,", logout: "Abmelden",
      promo_box_t: "Neukunden-Rabatt aktiv (-10%)", promo_box_s: "Wird automatisch im Warenkorb abgezogen.",
      promo_apply: "Im Warenkorb anwenden", promo_applied: "✓ Im Warenkorb aktiv",
      sec_orders: "Meine Bestellungen", no_orders: "Noch keine Bestellungen. Wählen Sie ein Design aus, um den Status hier zu verfolgen.",
      sec_saved: "Gespeicherte Designs", no_saved: "Noch keine Designs gespeichert.",
      sec_profile: "Firmendaten (füllt Warenkorb automatisch aus)", btn_save_prof: "Daten speichern", prof_saved: "✓ Gespeichert",
      news_kicker: "ERSTBESTELLUNG · -10% RABATT",
      news_h2: "Sichern Sie sich 10% Rabatt auf Ihre erste Website",
      news_sub: "Abonnieren Sie unseren Newsletter für neue Designs, SEO-Tipps und Ihren sofortigen -10% Code (WELCOME10).",
      news_ph: "Ihre E-Mail-Adresse...", news_btn: "-10% Code sichern →",
      news_ok: "✓ Code WELCOME10 freigeschaltet (-10% im Warenkorb)!",
      news_err: "Bitte geben Sie eine gültige E-Mail ein.",
      cart_promo_lbl: "Gutscheincode (-10%)", cart_promo_ph: "WELCOME10", cart_promo_btn: "Anwenden",
      cart_promo_ok: "✓ -10% aktiviert (WELCOME10)", cart_promo_bad: "Ungültiger Code.",
      save_design: "Speichern", saved_design: "Gespeichert"
    },
    es: {
      btn_login: "Iniciar sesión", btn_portal: "Panel Cliente", badge_10: "-10%",
      modal_kicker: "PANEL DE CLIENTE · 1ª COMPRA -10%", modal_title_auth: "Inicia sesión o crea tu cuenta",
      modal_sub_auth: "Crea una cuenta gratis para seguir el lanzamiento en 24h, guardar diseños y obtener -10% en tu primer pedido.",
      tab_login: "Acceder", tab_register: "Crear cuenta (-10%)",
      f_name: "Nombre / Negocio", f_email: "Correo electrónico", f_pass: "Contraseña", f_city: "Ciudad (opcional)",
      cb_news: "Suscribirme al boletín y activar -10% inmediato (WELCOME10)",
      btn_submit_login: "Entrar al Panel →", btn_submit_reg: "Crear cuenta y activar -10% →",
      err_fill: "Introduce un email válido y contraseña (mín. 4 caracteres).",
      err_exists: "Ya existe una cuenta con este email — inicia sesión.",
      err_wrong: "Email o contraseña incorrectos.",
      ok_reg: "✓ ¡Cuenta creada! Tu código -10% WELCOME10 ya está activo en el carrito.",
      welcome_hi: "Hola,", logout: "Cerrar sesión",
      promo_box_t: "Descuento 1ª compra activo (-10%)", promo_box_s: "Aplicado automáticamente en tu carrito.",
      promo_apply: "Aplicar al carrito", promo_applied: "✓ Activo en carrito",
      sec_orders: "Mis pedidos", no_orders: "Aún no tienes pedidos registrados.",
      sec_saved: "Diseños guardados", no_saved: "Aún no has guardado diseños.",
      sec_profile: "Datos del negocio (autocompleta el carrito)", btn_save_prof: "Guardar datos", prof_saved: "✓ Guardado",
      news_kicker: "OFERTA DE BIENVENIDA · -10%",
      news_h2: "Consigue un 10% de descuento en tu primera web",
      news_sub: "Suscríbete a nuestra newsletter y recibe al instante tu código -10% (WELCOME10) aplicado automáticamente en el carrito.",
      news_ph: "Tu correo electrónico...", news_btn: "Obtener -10% →",
      news_ok: "✓ ¡Código WELCOME10 activado (-10% en el carrito)!",
      news_err: "Introduce un correo válido.",
      cart_promo_lbl: "Código promocional (-10%)", cart_promo_ph: "WELCOME10", cart_promo_btn: "Aplicar",
      cart_promo_ok: "✓ -10% aplicado (WELCOME10)", cart_promo_bad: "Código no válido.",
      save_design: "Guardar", saved_design: "Guardado"
    },
    fr: {
      btn_login: "Connexion", btn_portal: "Espace Client", badge_10: "-10%",
      modal_kicker: "ESPACE CLIENT · 1ÈRE COMMANDE -10%", modal_title_auth: "Connexion ou Inscription",
      modal_sub_auth: "Créez un compte gratuit pour suivre votre site en 24h et profiter de -10% sur votre première commande.",
      tab_login: "Connexion", tab_register: "Créer un compte (-10%)",
      f_name: "Nom / Entreprise", f_email: "Adresse email", f_pass: "Mot de passe", f_city: "Ville (optionnel)",
      cb_news: "S'inscrire à la newsletter et activer -10% (WELCOME10)",
      btn_submit_login: "Accéder à l'espace →", btn_submit_reg: "Créer un compte (-10%) →",
      err_fill: "Veuillez saisir un email valide et un mot de passe (4 car. min).",
      err_exists: "Un compte existe déjà avec cet email.", err_wrong: "Email ou mot de passe incorrect.",
      ok_reg: "✓ Compte créé ! Code -10% WELCOME10 activé dans le panier.",
      welcome_hi: "Bonjour,", logout: "Déconnexion",
      promo_box_t: "Remise 1ère commande active (-10%)", promo_box_s: "Appliquée automatiquement au panier.",
      promo_apply: "Appliquer", promo_applied: "✓ Actif au panier",
      sec_orders: "Mes commandes", no_orders: "Aucune commande pour le moment.",
      sec_saved: "Designs sauvegardés", no_saved: "Aucun design sauvegardé.",
      sec_profile: "Infos entreprise", btn_save_prof: "Enregistrer", prof_saved: "✓ Enregistré",
      news_kicker: "OFFRE BIENVENUE · -10%", news_h2: "Profitez de -10% sur votre premier site web",
      news_sub: "Inscrivez-vous à la newsletter pour recevoir immédiatement votre code -10% (WELCOME10).",
      news_ph: "Votre adresse email...", news_btn: "Obtenir -10% →",
      news_ok: "✓ Code WELCOME10 activé (-10% au panier) !", news_err: "Veuillez saisir un email valide.",
      cart_promo_lbl: "Code promo (-10%)", cart_promo_ph: "WELCOME10", cart_promo_btn: "Appliquer",
      cart_promo_ok: "✓ -10% appliqué (WELCOME10)", cart_promo_bad: "Code invalide.",
      save_design: "Sauver", saved_design: "Sauvé"
    },
    ar: {
      btn_login: "تسجيل الدخول", btn_portal: "لوحة العميل", badge_10: "-10%",
      modal_kicker: "لوحة العميل · خصم 10% لأول طلب", modal_title_auth: "تسجيل الدخول أو إنشاء حساب",
      modal_sub_auth: "أنشئ حساباً مجانياً لمتابعة إطلاق موقعك خلال 24 ساعة واحصل على خصم 10% على أول طلب.",
      tab_login: "دخول", tab_register: "حساب جديد (-10%)",
      f_name: "الاسم / اسم الشركة", f_email: "البريد الإلكتروني", f_pass: "كلمة المرور", f_city: "المدينة (اختياري)",
      cb_news: "اشترك في النشرة البريدية واحصل فوراً على خصم 10% (WELCOME10)",
      btn_submit_login: "دخول إلى اللوحة ←", btn_submit_reg: "إنشاء حساب وتفعيل -10% ←",
      err_fill: "يرجى إدخال بريد إلكتروني صحيح وكلمة مرور (4 أحرف على الأقل).",
      err_exists: "يوجد حساب بهذا البريد بالفعل — سجل الدخول.", err_wrong: "البريد أو كلمة المرور غير صحيحة.",
      ok_reg: "✓ تم إنشاء الحساب وتفعيل كود الخصم WELCOME10 (-10%) في السلة!",
      welcome_hi: "مرحباً،", logout: "تسجيل الخروج",
      promo_box_t: "خصم أول طلب مفعل (-10%)", promo_box_s: "يُطبق تلقائياً داخل سلة التسوق.",
      promo_apply: "تطبيق في السلة", promo_applied: "✓ مفعل في السلة",
      sec_orders: "طلباتي", no_orders: "لا توجد طلبات حتى الآن.",
      sec_saved: "التصاميم المحفوظة", no_saved: "لا توجد تصاميم محفوظة بعد.",
      sec_profile: "بيانات الشركة المحفوظة", btn_save_prof: "حفظ البيانات", prof_saved: "✓ تم الحفظ",
      news_kicker: "عرض خاص · خصم 10% لأول طلب", news_h2: "احصل على خصم 10% على موقعك الأول",
      news_sub: "اشترك في نشرتنا البريدية واحصل فوراً على كود الخصم WELCOME10 مطبقاً تلقائياً في السلة.",
      news_ph: "أدخل بريدك الإلكتروني...", news_btn: "احصل على -10% ←",
      news_ok: "✓ تم تفعيل كود WELCOME10 (-10% في السلة)!", news_err: "يرجى إدخال بريد إلكتروني صحيح.",
      cart_promo_lbl: "كود الخصم (-10%)", cart_promo_ph: "WELCOME10", cart_promo_btn: "تطبيق",
      cart_promo_ok: "✓ تم تطبيق خصم 10% (WELCOME10)", cart_promo_bad: "كود غير صالح.",
      save_design: "حفظ", saved_design: "محفوظ"
    }
  };

  // Compact native translations for remaining 14 languages so ALL 20 regions have ZERO English leaks
  const EXTRA = {
    pt: ["Entrar","Painel do Cliente","PRIMEIRA COMPRA -10%","Entrar ou Criar Conta","Entrar","Criar Conta (-10%)","Nome / Empresa","E-mail","Senha","Cidade","Assinar newsletter e ativar -10% (WELCOME10)","Entrar →","Criar Conta (-10%) →","Sair","Desconto -10% ativo","Meus Pedidos","Designs Salvos","Dados da Empresa","Salvar","OFERTA -10%","Ganhe 10% de desconto no seu primeiro site","Inscreva-se na newsletter e ative o código WELCOME10 automaticamente no carrinho.","Seu e-mail...","Resgatar -10% →","✓ Código WELCOME10 ativado (-10%)!","Código promocional (-10%)","Aplicar","✓ -10% aplicado (WELCOME10)","Salvar","Salvo"],
    it: ["Accedi","Area Clienti","PRIMO ORDINE -10%","Accedi o Registrati","Accedi","Registrati (-10%)","Nome / Azienda","Email","Password","Città","Iscriviti alla newsletter per -10% (WELCOME10)","Accedi →","Crea Account (-10%) →","Esci","Sconto -10% attivo","I miei ordini","Design salvati","Dati aziendali","Salva","OFFERTA -10%","Ottieni il 10% di sconto sul tuo primo sito","Iscriviti alla newsletter e ricevi subito il codice WELCOME10 nel carrello.","La tua email...","Sblocca -10% →","✓ Codice WELCOME10 attivato (-10%)!","Codice sconto (-10%)","Applica","✓ -10% applicato (WELCOME10)","Salva","Salvato"],
    nl: ["Inloggen","Klantportaal","EERSTE BESTELLING -10%","Inloggen of Registreren","Inloggen","Account aanmaken (-10%)","Naam / Bedrijf","E-mailadres","Wachtwoord","Stad","Schrijf in voor nieuwsbrief & -10% (WELCOME10)","Inloggen →","Account & -10% →","Uitloggen","-10% korting actief","Mijn bestellingen","Opgeslagen ontwerpen","Bedrijfsgegevens","Opslaan","WELKOMSTACTIE -10%","Ontvang 10% korting op uw eerste website","Meld u aan voor de nieuwsbrief en activeer direct code WELCOME10 in uw winkelwagen.","Uw e-mailadres...","Claim -10% →","✓ Code WELCOME10 geactiveerd (-10%)!","Kortingscode (-10%)","Toepassen","✓ -10% toegepast (WELCOME10)","Bewaar","Bewaard"],
    ru: ["Войти","Личный кабинет","ПЕРВЫЙ ЗАКАЗ -10%","Вход или Регистрация","Войти","Регистрация (-10%)","Имя / Компания","Email","Пароль","Город","Подписаться на рассылку и получить -10% (WELCOME10)","Войти →","Создать аккаунт (-10%) →","Выйти","Скидка -10% активна","Мои заказы","Сохранённые дизайны","Данные компании","Сохранить","СКИДКА -10%","Получите скидку 10% на первый сайт","Подпишитесь на рассылку и мгновенно активируйте промокод WELCOME10 в корзине.","Ваш Email...","Получить -10% →","✓ Промокод WELCOME10 активирован (-10%)!","Промокод (-10%)","Применить","✓ Скидка -10% (WELCOME10)","Сохранить","Сохранено"],
    zh: ["登录","客户中心","首单立减 10%","登录或注册账号","登录","注册 (-10%)","姓名 / 公司名","电子邮箱","密码","城市","订阅资讯并立享首单 10% 优惠 (WELCOME10)","立即登录 →","注册并领取 -10% →","退出登录","首单 -10% 优惠已激活","我的订单","收藏的设计","公司资料","保存资料","新客专享 -10%","订阅领取首单网站 9 折优惠","订阅我们的最新设计与 SEO 资讯，立即在购物车自动激活 9 折优惠码 WELCOME10。","输入您的邮箱...","领取 -10% →","✓ 优惠码 WELCOME10 已激活 (-10%)！","优惠码 (-10%)","使用","✓ 已享 -10% (WELCOME10)","收藏","已收藏"],
    ja: ["ログイン","会員ページ","初回10%OFF","ログイン / 新規登録","ログイン","新規登録 (-10%)","お名前 / 会社名","メールアドレス","パスワード","都市","ニュースレター登録で初回10%OFF (WELCOME10)","ログイン →","登録して10%OFF →","ログアウト","初回10%OFF適用中","注文履歴","お気に入り","会社情報","保存","初回限定 -10%","初回サイト制作10%OFFクーポンを取得","ニュースレター登録で、カートに自動適用される10%OFFコード（WELCOME10）を即時発行。","メールアドレスを入力...","10%OFFを取得 →","✓ コード WELCOME10 が適用されました！","クーポンコード (-10%)","適用","✓ 10%OFF適用済み","保存","保存済"],
    ko: ["로그인","고객 포털","첫 구매 -10%","로그인 또는 회원가입","로그인","회원가입 (-10%)","이름 / 회사명","이메일","비밀번호","도시","뉴스레터 구독 및 -10% 할인 받기 (WELCOME10)","로그인 →","가입하고 -10% 받기 →","로그아웃","첫 구매 -10% 할인 활성","주문 내역","저장된 디자인","회사 정보","저장","첫 구매 혜택 -10%","첫 웹사이트 10% 할인 코드 받기","뉴스레터를 구독하면 장바구니에 자동 적용되는 10% 할인 코드(WELCOME10)를 드립니다.","이메일 주소 입력...","-10% 받기 →","✓ WELCOME10 할인(-10%)이 적용되었습니다!","프로모션 코드 (-10%)","적용","✓ -10% 적용됨","저장","저장됨"],
    hi: ["लॉगिन","क्लाइंट पोर्टल","पहला ऑर्डर -10%","लॉगिन या खाता बनाएँ","लॉगिन","खाता बनाएँ (-10%)","नाम / व्यवसाय","ईमेल","पासवर्ड","शहर","न्यूज़लेटर से जुड़ें और -10% पाएँ (WELCOME10)","लॉगिन करें →","खाता बनाएँ (-10%) →","लॉगआउट","-10% छूट सक्रिय","मेरे ऑर्डर","सहेजे गए डिज़ाइन","व्यवसाय विवरण","सहेजें","विशेष ऑफ़र -10%","अपनी पहली वेबसाइट पर 10% छूट पाएँ","न्यूज़लेटर सब्सक्राइब करें और कार्ट में तुरंत WELCOME10 (-10%) कोड सक्रिय करें।","अपना ईमेल लिखें...","-10% कोड पाएँ →","✓ कोड WELCOME10 सक्रिय हो गया (-10%)!","प्रोमो कोड (-10%)","लागू करें","✓ -10% लागू (WELCOME10)","सहेजें","सहेजा गया"],
    sv: ["Logga in","Kundportal","FÖRSTA KÖP -10%","Logga in eller Skapa konto","Logga in","Skapa konto (-10%)","Namn / Företag","E-postadress","Lösenord","Stad","Prenumerera & få -10% direkt (WELCOME10)","Logga in →","Skapa konto (-10%) →","Logga ut","-10% rabatt aktiv","Mina beställningar","Sparade designer","Företagsuppgifter","Spara","VÄLKOMSTERBJUDANDE -10%","Få 10% rabatt på din första hemsida","Prenumerera på vårt nyhetsbrev och aktivera koden WELCOME10 automatiskt i varukorgen.","Din e-postadress...","Få -10% →","✓ Kod WELCOME10 aktiverad (-10%)!","Rabattkod (-10%)","Använd","✓ -10% aktiv (WELCOME10)","Spara","Sparad"],
    cs: ["Přihlásit se","Klientský portál","PRVNÍ NÁKUP -10%","Přihlášení nebo Registrace","Přihlásit se","Registrace (-10%)","Jméno / Firma","E-mail","Heslo","Město","Odebírat newsletter a získat -10% (WELCOME10)","Přihlásit se →","Vytvořit účet (-10%) →","Odhlásit se","Sleva -10% aktivní","Moje objednávky","Uložené designy","Firemní údaje","Uložit","SLEVA -10% NA START","Získejte 10% slevu na svůj první web","Přihlaste se k newsletteru a okamžitě aktivujte slevový kód WELCOME10 v košíku.","Váš e-mail...","Získat -10% →","✓ Kód WELCOME10 aktivován (-10% v košíku)!","Slevový kód (-10%)","Použít","✓ -10% uplatněno (WELCOME10)","Uložit","Uloženo"],
    tr: ["Giriş Yap","Müşteri Paneli","İLK SİPARİŞ -10%","Giriş Yap veya Hesap Oluştur","Giriş Yap","Kayıt Ol (-10%)","Ad / Firma","E-posta","Şifre","Şehir","Bültene katıl ve anında -10% kazan (WELCOME10)","Giriş Yap →","Hesap Oluştur (-10%) →","Çıkış Yap","-10% İndirim Aktif","Siparişlerim","Kayıtlı Tasarımlar","Firma Bilgileri","Kaydet","HOŞ GELDİN İNDİRİMİ -10%","İlk web sitenizde %10 indirim kazanın","Bültenimize abone olun ve sepetinizde otomatik uygulanan WELCOME10 kodunu alın.","E-posta adresiniz...","-10% Kodu Al →","✓ WELCOME10 kodu aktif (-10% sepette)!","İndirim Kodu (-10%)","Uygula","✓ -10% uygulandı (WELCOME10)","Kaydet","Kaydedildi"],
    ro: ["Autentificare","Portal Client","PRIMA COMANDĂ -10%","Autentificare sau Cont Nou","Autentificare","Cont Nou (-10%)","Nume / Firmă","Email","Parolă","Oraș","Abonează-te la newsletter pentru -10% (WELCOME10)","Autentificare →","Creează cont (-10%) →","Deconectare","Reducere -10% activă","Comenzile mele","Designuri salvate","Date firmă","Salvează","OFERTĂ -10%","Primești 10% reducere la primul tău site","Abonează-te la newsletter și activează automat codul WELCOME10 în coș.","Adresa ta de email...","Activează -10% →","✓ Codul WELCOME10 este activ (-10%)!","Cod promoțional (-10%)","Aplică","✓ -10% aplicat (WELCOME10)","Salvează","Salvat"]
  };

  function t() {
    if (global.EntiuLang && global.EntiuLang.isReady && global.EntiuLang.isReady()) {
      const L = global.EntiuLang.t;
      const loc = global.EntiuLang.getLocale();
      const baseCode = loc.split("-")[0];
      const base = I18N[baseCode] || I18N.en;
      return Object.assign({}, base, {
        btn_login: L("auth_sign_in"),
        btn_portal: L("nav_portal"),
        tab_login: L("auth_sign_in"),
        tab_register: L("auth_register") + " (-10%)",
        f_name: L("auth_full_name"),
        f_email: L("auth_email"),
        f_pass: L("auth_password"),
        btn_submit_login: L("auth_sign_in"),
        btn_submit_reg: L("auth_register") + " (-10%)",
        logout: L("auth_sign_out"),
        sec_orders: L("portal_orders"),
        sec_saved: L("btn_favorites"),
        news_kicker: L("news_kicker"),
        news_h2: L("news_h2"),
        news_sub: L("news_sub"),
        news_ph: L("news_ph"),
        news_btn: L("news_btn"),
        news_ok: L("news_ok"),
        news_err: L("news_err"),
        cart_promo_lbl: L("cart_promo_lbl"),
        cart_promo_ph: L("cart_promo_ph"),
        cart_promo_btn: L("cart_promo_btn"),
        cart_promo_ok: L("cart_promo_ok", { code: "WELCOME10", pct: 10 }),
        cart_promo_bad: L("cart_promo_bad"),
        save_design: L("btn_favorites"),
        saved_design: L("btn_favorites")
      });
    }
    const code = global.EntiuI18n ? global.EntiuI18n.get() : "en";
    if (I18N[code]) return I18N[code];
    if (EXTRA[code]) {
      const a = EXTRA[code];
      return Object.assign({}, I18N.en, {
        btn_login: a[0], btn_portal: a[1], modal_kicker: a[2], modal_title_auth: a[3],
        tab_login: a[4], tab_register: a[5], f_name: a[6], f_email: a[7], f_pass: a[8], f_city: a[9],
        cb_news: a[10], btn_submit_login: a[11], btn_submit_reg: a[12], logout: a[13],
        promo_box_t: a[14], sec_orders: a[15], sec_saved: a[16], sec_profile: a[17], btn_save_prof: a[18],
        news_kicker: a[19], news_h2: a[20], news_sub: a[21], news_ph: a[22], news_btn: a[23], news_ok: a[24],
        cart_promo_lbl: a[25], cart_promo_btn: a[26], cart_promo_ok: a[27], save_design: a[28], saved_design: a[29]
      });
    }
    return I18N.en;
  }

  function escHtml(v) {
    return String(v == null ? "" : v)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function loadJSON(k, def) { try { return JSON.parse(localStorage.getItem(k) || "null") ?? def; } catch { return def; } }
  function loadJsonArray(k) { const v = loadJSON(k, []); return Array.isArray(v) ? v.filter(x => x && typeof x === "object" && !Array.isArray(x)) : []; }
  function loadJsonObject(k) { const v = loadJSON(k, {}); return v && typeof v === "object" && !Array.isArray(v) ? v : {}; }
  function saveJSON(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch {} }

  function getSession() { const v = loadJSON(SESSION_KEY, null); return v && typeof v === "object" && !Array.isArray(v) ? v : null; }
  function setSession(u) { saveJSON(SESSION_KEY, u); syncCartProfile(u); renderHeaderBtn(); }
  function getPromo() { const v = loadJSON(PROMO_KEY, null); return v && typeof v === "object" && !Array.isArray(v) ? v : null; }
  function getOrders() { return loadJsonArray(ORDERS_KEY); }
  function getSavedDesigns() { return loadJsonArray(SAVED_KEY); }

  function activatePromo(code, source) {
    const clean = String(code || "").trim().toUpperCase();
    if (!VALID_CODES.includes(clean)) return false;
    saveJSON(PROMO_KEY, { code: clean, percent: 10, source: source || "promo", at: Date.now() });
    if (global.EntiuCart && global.EntiuCart.render) global.EntiuCart.render();
    return true;
  }

  function getDiscountPercent() {
    const p = getPromo();
    if (!p || typeof p.code !== "string" || !p.code.trim()) return 0;
    const n = p.percent !== undefined ? Number(p.percent) : 0;
    if (!Number.isFinite(n) || n <= 0) return 0;
    return Math.min(90, Math.floor(n));
  }

  function getPromoCode() {
    const p = getPromo();
    return p && typeof p.code === "string" && p.code.trim() ? p.code.trim() : "";
  }

  function recordOrder(order) {
    const list = getOrders();
    list.unshift(Object.assign({ id: "ORD-" + String(Date.now()).slice(-6), date: new Date().toISOString().slice(0, 10) }, order));
    saveJSON(ORDERS_KEY, list.slice(0, 25));
  }

  function toggleSavedDesign(code, bizName) {
    let list = getSavedDesigns();
    const exists = list.some(x => x && x.code === code);
    if (exists) list = list.filter(x => x && x.code !== code);
    else list.unshift({ code, bizName: bizName || code, at: Date.now() });
    saveJSON(SAVED_KEY, list.slice(0, 30));
    return !exists;
  }

  function isSavedDesign(code) {
    return getSavedDesigns().some(x => x && x.code === code);
  }

  function syncCartProfile(u) {
    if (!u) return;
    const setIfEmpty = (id, val) => { const el = document.getElementById(id); if (el && !el.value && typeof val === "string" && val) el.value = val; };
    setIfEmpty("drawerBiz", u.name);
    setIfEmpty("drawerEmail", u.email);
    setIfEmpty("drawerCity", u.city);
  }

  function notifyOwner(subject, payload) {
    if (window.location.hostname === "127.0.0.1" || window.location.hostname === "localhost") return;
    const apiBase = (global.EntiuGlobal && global.EntiuGlobal.API_BASE) || "https://entiu-global-api.agentaiuk90.workers.dev";
    const email = (payload && (payload.Email || payload.email)) || "hello@entiu.store";
    fetch(apiBase + "/api/tickets", {
      method: "POST",
      headers: { "Content-Type": "application/json", "Accept": "application/json" },
      body: JSON.stringify({
        email: email,
        subject: subject,
        message: JSON.stringify(Object.assign({ Page: window.location.href }, payload || {}))
      })
    }).catch(() => {});
  }

  function renderHeaderBtn() {
    const slot = document.getElementById("clientPortalSlot");
    if (!slot) return;
    const s = t();
    const u = getSession();
    if (u) {
      const init = String((typeof u.name === "string" && u.name) || (typeof u.email === "string" && u.email) || "U").charAt(0).toUpperCase();
      slot.innerHTML = `
        <button onclick="EntiuPortal.open()" class="inline-flex items-center gap-2 rounded-full border border-emerald-200 bg-emerald-50 px-3 py-1.5 text-xs font-bold text-emerald-950 hover:bg-emerald-100 transition cursor-pointer">
          <span class="flex h-5 w-5 items-center justify-center rounded-full bg-zinc-950 text-[10px] font-extrabold text-white">${escHtml(init)}</span>
          <span class="hidden sm:inline max-w-[110px] truncate">${escHtml((typeof u.name === "string" && u.name) ? u.name : s.btn_portal)}</span>
        </button>`;
    } else {
      slot.innerHTML = `
        <button onclick="EntiuPortal.open('register')" class="inline-flex items-center gap-1.5 rounded-full border border-zinc-200 bg-white px-3 py-1.5 text-xs font-bold text-zinc-800 hover:border-zinc-900 hover:text-zinc-950 transition cursor-pointer">
          <svg class="h-3.5 w-3.5 text-zinc-500" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" d="M15.75 6a3.75 3.75 0 1 1-7.5 0 3.75 3.75 0 0 1 7.5 0ZM4.501 20.118a7.5 7.5 0 0 1 14.998 0A17.933 17.933 0 0 1 12 21.75c-2.676 0-5.216-.584-7.499-1.632Z"/></svg>
          <span class="hidden sm:inline">${s.btn_login}</span>
          <span class="rounded-full bg-emerald-400 px-1.5 py-0.5 text-[9px] font-extrabold text-zinc-950">${s.badge_10}</span>
        </button>`;
    }
  }

  function applyNewsletterStrings() {
    const s = t();
    const map = {
      newsKicker: s.news_kicker, newsH2: s.news_h2, newsSub: s.news_sub, newsBtn: s.news_btn
    };
    Object.keys(map).forEach(id => {
      const el = document.getElementById(id);
      if (el) el.textContent = map[id];
    });
    const inp = document.getElementById("newsEmailInput");
    if (inp) inp.placeholder = s.news_ph;
  }

  function submitNewsletter(e) {
    if (e) e.preventDefault();
    const s = t();
    const inp = document.getElementById("newsEmailInput");
    const st = document.getElementById("newsStatus");
    const email = (inp?.value || "").trim();
    if (!email || !email.includes("@")) {
      if (st) st.innerHTML = `<span class="text-rose-400 font-semibold">${s.news_err}</span>`;
      return;
    }
    activatePromo("WELCOME10", "newsletter");
    notifyOwner(`NEWSLETTER -10% SUBSCRIBER — ${email}`, { Email: email, PromoCode: "WELCOME10", Language: global.EntiuI18n ? global.EntiuI18n.get() : "en" });
    if (inp) inp.value = "";
    if (st) st.innerHTML = `<span class="text-emerald-300 font-bold">${s.news_ok}</span>`;
  }

  function ensureModal() {
    if (document.getElementById("entiuPortalModal")) return;
    const wrap = document.createElement("div");
    wrap.id = "entiuPortalModal";
    wrap.className = "fixed inset-0 z-[70] hidden items-center justify-center bg-black/55 p-4 backdrop-blur-xs";
    wrap.addEventListener("click", (e) => { if (e.target === wrap) close(); });
    document.body.appendChild(wrap);
  }

  let authTab = "register";

  function renderModal() {
    ensureModal();
    const wrap = document.getElementById("entiuPortalModal");
    const s = t();
    const u = getSession();
    const dir = (global.EntiuI18n && global.EntiuI18n.region().dir) || "ltr";

    if (!u) {
      wrap.innerHTML = `
        <div dir="${dir}" class="w-full max-w-md rounded-3xl border border-zinc-200 bg-white p-6 shadow-2xl">
          <div class="flex items-start justify-between gap-3">
            <div>
              <span class="inline-flex rounded-full bg-emerald-100 px-2.5 py-0.5 text-[10px] font-extrabold uppercase tracking-wider text-emerald-800">${s.modal_kicker}</span>
              <h3 class="mt-2 font-display text-xl font-extrabold text-zinc-950">${s.modal_title_auth}</h3>
              <p class="mt-1 text-xs text-zinc-500">${s.modal_sub_auth}</p>
            </div>
            <button onclick="EntiuPortal.close()" class="rounded-full border border-zinc-200 px-2.5 py-1 text-xs text-zinc-500 hover:text-zinc-950 cursor-pointer">✕</button>
          </div>
          <div class="mt-4 grid grid-cols-2 rounded-xl bg-zinc-100 p-1 text-xs font-bold">
            <button onclick="EntiuPortal.setTab('login')" class="rounded-lg py-2 transition cursor-pointer ${authTab === 'login' ? 'bg-white text-zinc-950 shadow-2xs' : 'text-zinc-600'}">${s.tab_login}</button>
            <button onclick="EntiuPortal.setTab('register')" class="rounded-lg py-2 transition cursor-pointer ${authTab === 'register' ? 'bg-white text-zinc-950 shadow-2xs' : 'text-zinc-600'}">${s.tab_register}</button>
          </div>
          <form onsubmit="EntiuPortal.submitAuth(event)" class="mt-4 space-y-3">
            ${authTab === "register" ? `
              <div>
                <label class="text-[11px] font-bold text-zinc-700">${s.f_name}</label>
                <input id="epName" type="text" required class="mt-1 w-full rounded-xl border border-zinc-200 px-3.5 py-2.5 text-xs text-zinc-950 focus:border-zinc-950 focus:outline-none" />
              </div>` : ""}
            <div>
              <label class="text-[11px] font-bold text-zinc-700">${s.f_email}</label>
              <input id="epEmail" type="email" required class="mt-1 w-full rounded-xl border border-zinc-200 px-3.5 py-2.5 text-xs text-zinc-950 focus:border-zinc-950 focus:outline-none" />
            </div>
            <div>
              <label class="text-[11px] font-bold text-zinc-700">${s.f_pass}</label>
              <input id="epPass" type="password" required minlength="4" class="mt-1 w-full rounded-xl border border-zinc-200 px-3.5 py-2.5 text-xs text-zinc-950 focus:border-zinc-950 focus:outline-none" />
            </div>
            ${authTab === "register" ? `
              <label class="flex items-start gap-2 rounded-xl border border-emerald-200 bg-emerald-50/70 p-2.5 text-[11px] font-semibold text-emerald-950 cursor-pointer">
                <input id="epNewsCb" type="checkbox" checked class="mt-0.5 accent-zinc-950" />
                <span>${s.cb_news}</span>
              </label>` : ""}
            <button type="submit" class="w-full rounded-full bg-zinc-950 py-3 text-xs font-extrabold text-white hover:bg-zinc-800 transition cursor-pointer">
              ${authTab === "register" ? s.btn_submit_reg : s.btn_submit_login}
            </button>
            <div id="epAuthStatus" class="text-center text-xs min-h-[16px]"></div>
          </form>
        </div>`;
    } else {
      const orders = getOrders();
      const saved = getSavedDesigns();
      const promoOn = getDiscountPercent() > 0;
      wrap.innerHTML = `
        <div dir="${dir}" class="w-full max-w-lg max-h-[88vh] overflow-y-auto rounded-3xl border border-zinc-200 bg-white p-6 shadow-2xl space-y-5">
          <div class="flex items-center justify-between border-b border-zinc-200 pb-4">
            <div>
              <div class="text-[11px] font-bold uppercase tracking-wider text-emerald-700">${escHtml(s.welcome_hi)} ${escHtml(u.name || u.email)}</div>
              <div class="font-display text-lg font-extrabold text-zinc-950">${escHtml(s.btn_portal)}</div>
              <div class="text-[11px] text-zinc-600">${escHtml(u.email)}</div>
            </div>
            <div class="flex items-center gap-2">
              <button onclick="EntiuPortal.logout()" class="rounded-full border border-zinc-200 px-3 py-1 text-[11px] font-bold text-zinc-600 hover:border-rose-300 hover:text-rose-600 cursor-pointer">${s.logout}</button>
              <button onclick="EntiuPortal.close()" class="rounded-full border border-zinc-200 px-2.5 py-1 text-xs text-zinc-600 hover:text-zinc-950 cursor-pointer">✕</button>
            </div>
          </div>

          <div class="rounded-2xl border border-emerald-200 bg-emerald-50 p-4 flex items-center justify-between gap-3">
            <div>
              <div class="text-xs font-extrabold text-emerald-950">${s.promo_box_t}</div>
              <div class="text-[11px] text-emerald-800">${s.promo_box_s} <code class="rounded bg-white px-1.5 py-0.5 font-mono font-extrabold text-zinc-950">WELCOME10</code></div>
            </div>
            <button onclick="EntiuPortal.activatePromo('WELCOME10','portal');EntiuPortal.renderModal();" class="shrink-0 rounded-full ${promoOn ? 'bg-emerald-700 text-white' : 'bg-zinc-950 text-white'} px-3.5 py-1.5 text-[11px] font-extrabold cursor-pointer">
              ${promoOn ? s.promo_applied : s.promo_apply}
            </button>
          </div>

          <div>
            <div class="text-[11px] font-bold uppercase tracking-wider text-zinc-600 mb-2">${s.sec_orders} (${orders.length})</div>
            ${orders.length ? `<div class="space-y-2">${orders.map(o => `
              <div class="rounded-xl border border-zinc-200 bg-zinc-50 p-3 flex items-center justify-between text-xs">
                <div>
                  <div class="font-bold text-zinc-950">${escHtml(o.id)} · ${escHtml(o.date)}</div>
                  <div class="text-[11px] text-zinc-600">${escHtml(o.items || "")}</div>
                </div>
                <span class="rounded-full bg-emerald-100 px-2.5 py-0.5 text-[10px] font-extrabold text-emerald-800">${escHtml(o.total || "")}</span>
              </div>`).join("")}</div>` : `<div class="rounded-xl border border-dashed border-zinc-200 p-3.5 text-xs text-zinc-600">${s.no_orders}</div>`}
          </div>

          <div>
            <div class="text-[11px] font-bold uppercase tracking-wider text-zinc-600 mb-2">${s.sec_saved} (${saved.length})</div>
            ${saved.length ? `<div class="grid grid-cols-2 gap-2">${saved.map(d => `
              <a href="preview.html?id=${encodeURIComponent(d.code || "")}" class="rounded-xl border border-zinc-200 bg-white p-2.5 text-xs hover:border-zinc-900 transition flex items-center justify-between">
                <span class="font-bold text-zinc-900 truncate">${escHtml(d.code)}</span>
                <span class="text-[10px] font-bold text-emerald-700">↗</span>
              </a>`).join("")}</div>` : `<div class="rounded-xl border border-dashed border-zinc-200 p-3.5 text-xs text-zinc-600">${s.no_saved}</div>`}
          </div>

          <form onsubmit="EntiuPortal.saveProfile(event)" class="rounded-2xl border border-zinc-200 bg-[#fafafa] p-4 space-y-2.5">
            <div class="text-[11px] font-bold uppercase tracking-wider text-zinc-600">${s.sec_profile}</div>
            <div class="grid grid-cols-2 gap-2">
              <input id="epProfName" type="text" value="${escHtml(u.name || "")}" placeholder="${escHtml(s.f_name)}" class="rounded-xl border border-zinc-200 bg-white px-3 py-2 text-xs text-zinc-950" />
              <input id="epProfCity" type="text" value="${escHtml(u.city || "")}" placeholder="${escHtml(s.f_city)}" class="rounded-xl border border-zinc-200 bg-white px-3 py-2 text-xs text-zinc-950" />
            </div>
            <div class="flex items-center justify-between">
              <button type="submit" class="rounded-full bg-zinc-950 px-4 py-1.5 text-[11px] font-extrabold text-white hover:bg-zinc-800 cursor-pointer">${s.btn_save_prof}</button>
              <span id="epProfStatus" class="text-[11px] font-bold text-emerald-700"></span>
            </div>
          </form>
        </div>`;
    }
  }

  function submitAuth(e) {
    if (e) e.preventDefault();
    const s = t();
    const email = (document.getElementById("epEmail")?.value || "").trim().toLowerCase();
    const pass = (document.getElementById("epPass")?.value || "").trim();
    const st = document.getElementById("epAuthStatus");
    if (!email || !email.includes("@") || pass.length < 4) {
      if (st) st.innerHTML = `<span class="text-rose-600 font-semibold">${s.err_fill}</span>`;
      return;
    }
    const accounts = loadJsonObject(ACCOUNTS_KEY);
    if (authTab === "register") {
      if (accounts[email]) {
        if (st) st.innerHTML = `<span class="text-rose-600 font-semibold">${s.err_exists}</span>`;
        return;
      }
      const name = (document.getElementById("epName")?.value || "").trim();
      const news = !!document.getElementById("epNewsCb")?.checked;
      const user = { email, name, pass, city: "", newsletter: news, createdAt: Date.now() };
      accounts[email] = user;
      saveJSON(ACCOUNTS_KEY, accounts);
      activatePromo("WELCOME10", "register");
      setSession({ email, name, city: "" });
      notifyOwner(`NEW CLIENT ACCOUNT (-10%) — ${name || email}`, { Name: name, Email: email, Newsletter: news ? "Yes" : "No", PromoCode: "WELCOME10" });
      renderModal();
    } else {
      const acc = accounts[email];
      if (!acc || typeof acc !== "object" || Array.isArray(acc) || acc.pass !== pass) {
        if (st) st.innerHTML = `<span class="text-rose-600 font-semibold">${s.err_wrong}</span>`;
        return;
      }
      setSession({ email: acc.email, name: acc.name, city: acc.city || "" });
      renderModal();
    }
  }

  function saveProfile(e) {
    if (e) e.preventDefault();
    const u = getSession();
    if (!u) return;
    const name = (document.getElementById("epProfName")?.value || "").trim();
    const city = (document.getElementById("epProfCity")?.value || "").trim();
    const accounts = loadJsonObject(ACCOUNTS_KEY);
    if (typeof u.email === "string" && accounts[u.email] && typeof accounts[u.email] === "object" && !Array.isArray(accounts[u.email])) {
      accounts[u.email].name = name;
      accounts[u.email].city = city;
      saveJSON(ACCOUNTS_KEY, accounts);
    }
    setSession({ email: u.email, name, city });
    const st = document.getElementById("epProfStatus");
    if (st) st.textContent = t().prof_saved;
  }

  function logout() {
    localStorage.removeItem(SESSION_KEY);
    renderHeaderBtn();
    renderModal();
  }

  function open(tab) {
    if (tab) authTab = tab;
    renderModal();
    const wrap = document.getElementById("entiuPortalModal");
    wrap.classList.remove("hidden");
    wrap.classList.add("flex");
  }

  function close() {
    const wrap = document.getElementById("entiuPortalModal");
    if (!wrap) return;
    wrap.classList.add("hidden");
    wrap.classList.remove("flex");
  }

  function setTab(tab) { authTab = tab; renderModal(); }

  function boot() {
    renderHeaderBtn();
    applyNewsletterStrings();
    syncCartProfile(getSession());
    const refresh = () => {
      renderHeaderBtn();
      applyNewsletterStrings();
      const m = document.getElementById("entiuPortalModal");
      if (m && !m.classList.contains("hidden")) renderModal();
    };
    global.addEventListener("entiu:lang", refresh);
    if (global.EntiuI18n) {
      global.EntiuI18n.onChange(refresh);
    }
  }

  global.EntiuPortal = {
    open, close, setTab, submitAuth, saveProfile, logout, submitNewsletter,
    activatePromo, getDiscountPercent, getPromoCode, getOrders, getSavedDesigns, recordOrder,
    toggleSavedDesign, isSavedDesign, getSession, t, renderModal
  };

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", boot);
  else boot();
})(window);
