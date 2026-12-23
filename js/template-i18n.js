/**
 * ENTIU GLOBAL 4.2 — Live 34-Language Template Runtime Translator (60 Templates / 360 Pages)
 *
 * Works seamlessly inside:
 *  - All 360 template HTML pages (templates/v4/ENTIU-.../index.html & subpages)
 *  - Product page live iframes (postMessage instant switching without reload)
 *  - Standalone full-screen Live Demo tabs (?tpl_lang=pl, ?lang=de, or saved preference)
 *  - Product & Marketplace cards (translating [data-tpl-str] style subtitles)
 */
(function (global) {
  "use strict";

  const RTL_LOCALES = new Set(["ar", "he"]);
  const FONT_URLS = {
    ar: "https://fonts.googleapis.com/css2?family=Noto+Sans+Arabic:wght@400;600;700;800&display=swap",
    he: "https://fonts.googleapis.com/css2?family=Noto+Sans+Hebrew:wght@400;600;700;800&display=swap",
    hi: "https://fonts.googleapis.com/css2?family=Noto+Sans+Devanagari:wght@400;600;700;800&display=swap",
    ja: "https://fonts.googleapis.com/css2?family=Noto+Sans+JP:wght@400;600;700;800&display=swap",
    ko: "https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@400;600;700;800&display=swap",
    "zh-cn": "https://fonts.googleapis.com/css2?family=Noto+Sans+SC:wght@400;600;700;800&display=swap",
    "zh-tw": "https://fonts.googleapis.com/css2?family=Noto+Sans+TC:wght@400;600;700;800&display=swap",
    th: "https://fonts.googleapis.com/css2?family=Noto+Sans+Thai:wght@400;600;700;800&display=swap",
  };
  const BCP47 = {
    "en-us": "en-US", "en-gb": "en-GB", pl: "pl-PL", de: "de-DE",
    fr: "fr-FR", es: "es-ES", "es-mx": "es-MX", it: "it-IT",
    pt: "pt-PT", "pt-br": "pt-BR", nl: "nl-NL", "fr-ca": "fr-CA",
    cs: "cs-CZ", sk: "sk-SK", ro: "ro-RO", hu: "hu-HU",
    sv: "sv-SE", no: "nb-NO", da: "da-DK", fi: "fi-FI",
    el: "el-GR", tr: "tr-TR", uk: "uk-UA", ru: "ru-RU",
    ar: "ar-AE", he: "he-IL", hi: "hi-IN", "zh-cn": "zh-CN",
    "zh-tw": "zh-TW", ja: "ja-JP", ko: "ko-KR", id: "id-ID",
    vi: "vi-VN", th: "th-TH",
  };
  const ALIASES = {
    en: "en-gb", "fr-fr": "fr", "es-es": "es", "pt-pt": "pt",
    nb: "no", zh: "zh-cn", ua: "uk", gr: "el", jp: "ja", kr: "ko", iw: "he",
  };

  // Localized form data-success-msg fallback dictionary (all 34 canonical languages)
  const SUCCESS_MSG_MAP = {"en-gb":{"Demo prospectus request recorded locally for Clarendon Language Institute (Sample). Connect a live admissions endpoint prior to launch.":"Demo prospectus request recorded locally for Clarendon Language Institute (Sample). Connect a live admissions endpoint prior to launch.","Enrolment brief validated locally for Clarendon Language Institute (Sample). Connect a live admissions webhook before launch.":"Enrolment brief validated locally for Clarendon Language Institute (Sample). Connect a live admissions webhook before launch.","Executive dossier request validated locally for Aethelgard Executive Academy (Sample). Connect a live CRM endpoint before launch.":"Executive dossier request validated locally for Aethelgard Executive Academy (Sample). Connect a live CRM endpoint before launch.","Executive nomination validated locally for Aethelgard Executive Academy (Sample).":"Executive nomination validated locally for Aethelgard Executive Academy (Sample).","Placement diagnostic request validated locally for LinguaBridge Studio (Sample).":"Placement diagnostic request validated locally for LinguaBridge Studio (Sample).","Quick placement check validated locally for LinguaBridge Studio (Sample). Visit placement-test.html for full scheduling.":"Quick placement check validated locally for LinguaBridge Studio (Sample). Visit placement-test.html for full scheduling."},"en-us":{"Demo prospectus request recorded locally for Clarendon Language Institute (Sample). Connect a live admissions endpoint prior to launch.":"Demo prospectus request recorded locally for Clarendon Language Institute (Sample). Connect a live admissions endpoint prior to launch.","Enrolment brief validated locally for Clarendon Language Institute (Sample). Connect a live admissions webhook before launch.":"Enrollment brief validated locally for Clarendon Language Institute (Sample). Connect a live admissions webhook before launch.","Executive dossier request validated locally for Aethelgard Executive Academy (Sample). Connect a live CRM endpoint before launch.":"Executive dossier request validated locally for Aethelgard Executive Academy (Sample). Connect a live CRM endpoint before launch.","Executive nomination validated locally for Aethelgard Executive Academy (Sample).":"Executive nomination validated locally for Aethelgard Executive Academy (Sample).","Placement diagnostic request validated locally for LinguaBridge Studio (Sample).":"Placement diagnostic request validated locally for LinguaBridge Studio (Sample).","Quick placement check validated locally for LinguaBridge Studio (Sample). Visit placement-test.html for full scheduling.":"Quick placement check validated locally for LinguaBridge Studio (Sample). Visit placement-test.html for full scheduling."},"ar":{"Demo prospectus request recorded locally for Clarendon Language Institute (Sample). Connect a live admissions endpoint prior to launch.":"طلب نشرة الإصدار التجريبي مسجل محليًا لمعهد كلارندون للغات (نموذج). قم بتوصيل نقطة نهاية القبول المباشر قبل الإطلاق.","Enrolment brief validated locally for Clarendon Language Institute (Sample). Connect a live admissions webhook before launch.":"تم التحقق من صحة ملخص التسجيل محليًا لمعهد كلارندون للغات (نموذج). قم بتوصيل خطاف القبول المباشر على الويب قبل الإطلاق.","Executive dossier request validated locally for Aethelgard Executive Academy (Sample). Connect a live CRM endpoint before launch.":"تم التحقق من صحة طلب الملف التنفيذي محليًا لأكاديمية Aethelgard التنفيذية (نموذج). قم بتوصيل نقطة نهاية CRM مباشرة قبل الإطلاق.","Executive nomination validated locally for Aethelgard Executive Academy (Sample).":"تم التحقق من صحة الترشيح التنفيذي محليًا لأكاديمية Aethelgard التنفيذية (نموذج).","Placement diagnostic request validated locally for LinguaBridge Studio (Sample).":"تم التحقق من صحة طلب تشخيص الموضع محليًا لـ LinguaBridge Studio (نموذج).","Quick placement check validated locally for LinguaBridge Studio (Sample). Visit placement-test.html for full scheduling.":"تم التحقق من صحة فحص الموضع السريع محليًا لـ LinguaBridge Studio (نموذج). تفضل بزيارة placement-test.html للحصول على الجدولة الكاملة."},"cs":{"Demo prospectus request recorded locally for Clarendon Language Institute (Sample). Connect a live admissions endpoint prior to launch.":"Žádost o demo prospekt zaznamenaná lokálně pro Clarendon Language Institute (vzor). Před spuštěním připojte koncový bod živého příjmu.","Enrolment brief validated locally for Clarendon Language Institute (Sample). Connect a live admissions webhook before launch.":"Stručný zápis ověřen místně pro Clarendon Language Institute (ukázka). Před spuštěním připojte webhook živého příjmu.","Executive dossier request validated locally for Aethelgard Executive Academy (Sample). Connect a live CRM endpoint before launch.":"Žádost o výkonnou dokumentaci ověřená místně pro Aethelgard Executive Academy (vzor). Před spuštěním připojte živý koncový bod CRM.","Executive nomination validated locally for Aethelgard Executive Academy (Sample).":"Nominace na výkonného pracovníka ověřená místně pro Aethelgard Executive Academy (ukázka).","Placement diagnostic request validated locally for LinguaBridge Studio (Sample).":"Požadavek na diagnostiku umístění ověřen lokálně pro LinguaBridge Studio (ukázka).","Quick placement check validated locally for LinguaBridge Studio (Sample). Visit placement-test.html for full scheduling.":"Rychlá kontrola umístění ověřená lokálně pro LinguaBridge Studio (ukázka). Úplné plánování naleznete na adrese placement-test.html."},"da":{"Demo prospectus request recorded locally for Clarendon Language Institute (Sample). Connect a live admissions endpoint prior to launch.":"Anmodning om demoprospekt optaget lokalt for Clarendon Language Institute (prøve). Tilslut et live-admissionsslutpunkt før lancering.","Enrolment brief validated locally for Clarendon Language Institute (Sample). Connect a live admissions webhook before launch.":"Tilmeldingsoversigt valideret lokalt for Clarendon Language Institute (eksempel). Tilslut en live-admissions-webhook før lancering.","Executive dossier request validated locally for Aethelgard Executive Academy (Sample). Connect a live CRM endpoint before launch.":"Executive dossier anmodning valideret lokalt for Aethelgard Executive Academy (prøve). Tilslut et live CRM-slutpunkt før lancering.","Executive nomination validated locally for Aethelgard Executive Academy (Sample).":"Executive nominering valideret lokalt for Aethelgard Executive Academy (prøve).","Placement diagnostic request validated locally for LinguaBridge Studio (Sample).":"Anmodning om placeringsdiagnose valideret lokalt for LinguaBridge Studio (prøve).","Quick placement check validated locally for LinguaBridge Studio (Sample). Visit placement-test.html for full scheduling.":"Hurtig placeringskontrol valideret lokalt for LinguaBridge Studio (prøve). Besøg placement-test.html for fuld planlægning."},"de":{"Demo prospectus request recorded locally for Clarendon Language Institute (Sample). Connect a live admissions endpoint prior to launch.":"Demo-Prospektanforderung, lokal für das Clarendon Language Institute aufgezeichnet (Beispiel). Verbinden Sie vor dem Start einen Live-Zulassungsendpunkt.","Enrolment brief validated locally for Clarendon Language Institute (Sample). Connect a live admissions webhook before launch.":"Vor Ort validierte Anmeldeunterlagen für das Clarendon Language Institute (Beispiel). Verbinden Sie vor dem Start einen Live-Zulassungs-Webhook.","Executive dossier request validated locally for Aethelgard Executive Academy (Sample). Connect a live CRM endpoint before launch.":"Anforderung eines Executive-Dossiers vor Ort für die Aethelgard Executive Academy validiert (Beispiel). Verbinden Sie vor dem Start einen Live-CRM-Endpunkt.","Executive nomination validated locally for Aethelgard Executive Academy (Sample).":"Vor Ort validierte Executive-Nominierung für die Aethelgard Executive Academy (Beispiel).","Placement diagnostic request validated locally for LinguaBridge Studio (Sample).":"Platzierungsdiagnoseanforderung lokal für LinguaBridge Studio (Beispiel) validiert.","Quick placement check validated locally for LinguaBridge Studio (Sample). Visit placement-test.html for full scheduling.":"Lokal validierte schnelle Platzierungsprüfung für LinguaBridge Studio (Beispiel). Für eine vollständige Planung besuchen Sie placement-test.html."},"el":{"Demo prospectus request recorded locally for Clarendon Language Institute (Sample). Connect a live admissions endpoint prior to launch.":"Αίτημα επίδειξης ενημερωτικού δελτίου καταγράφηκε τοπικά για το Clarendon Language Institute (Δείγμα). Συνδέστε ένα ζωντανό τελικό σημείο εισδοχής πριν από την κυκλοφορία.","Enrolment brief validated locally for Clarendon Language Institute (Sample). Connect a live admissions webhook before launch.":"Η σύνοψη εγγραφής επικυρώθηκε τοπικά για το Clarendon Language Institute (Δείγμα). Συνδέστε ένα webhook ζωντανών εισαγωγών πριν από την κυκλοφορία.","Executive dossier request validated locally for Aethelgard Executive Academy (Sample). Connect a live CRM endpoint before launch.":"Το αίτημα εκτελεστικού φακέλου επικυρώθηκε τοπικά για την Aethelgard Executive Academy (Δείγμα). Συνδέστε ένα ζωντανό τελικό σημείο CRM πριν από την εκκίνηση.","Executive nomination validated locally for Aethelgard Executive Academy (Sample).":"Η υποψηφιότητα για στελέχη επικυρώθηκε τοπικά για την Aethelgard Executive Academy (Δείγμα).","Placement diagnostic request validated locally for LinguaBridge Studio (Sample).":"Το διαγνωστικό αίτημα τοποθέτησης επικυρώθηκε τοπικά για το LinguaBridge Studio (Δείγμα).","Quick placement check validated locally for LinguaBridge Studio (Sample). Visit placement-test.html for full scheduling.":"Ο γρήγορος έλεγχος τοποθέτησης επικυρώθηκε τοπικά για το LinguaBridge Studio (Δείγμα). Επισκεφτείτε το placement-test.html για πλήρη προγραμματισμό."},"es":{"Demo prospectus request recorded locally for Clarendon Language Institute (Sample). Connect a live admissions endpoint prior to launch.":"Solicitud de prospecto de demostración registrada localmente para Clarendon Language Institute (muestra). Conecte un punto final de admisiones en vivo antes del lanzamiento.","Enrolment brief validated locally for Clarendon Language Institute (Sample). Connect a live admissions webhook before launch.":"Resumen de inscripción validado localmente para Clarendon Language Institute (muestra). Conecte un webhook de admisiones en vivo antes del lanzamiento.","Executive dossier request validated locally for Aethelgard Executive Academy (Sample). Connect a live CRM endpoint before launch.":"Solicitud de expediente ejecutivo validada localmente para Aethelgard Executive Academy (muestra). Conecte un punto final de CRM en vivo antes del lanzamiento.","Executive nomination validated locally for Aethelgard Executive Academy (Sample).":"Nominación ejecutiva validada localmente para Aethelgard Executive Academy (muestra).","Placement diagnostic request validated locally for LinguaBridge Studio (Sample).":"Solicitud de diagnóstico de ubicación validada localmente para LinguaBridge Studio (muestra).","Quick placement check validated locally for LinguaBridge Studio (Sample). Visit placement-test.html for full scheduling.":"Comprobación de ubicación rápida validada localmente para LinguaBridge Studio (muestra). Visite placement-test.html para conocer la programación completa."},"es-mx":{"Demo prospectus request recorded locally for Clarendon Language Institute (Sample). Connect a live admissions endpoint prior to launch.":"Solicitud de prospecto de demostración registrada localmente para Clarendon Language Institute (muestra). Conecte un punto final de admisiones en vivo antes del lanzamiento.","Enrolment brief validated locally for Clarendon Language Institute (Sample). Connect a live admissions webhook before launch.":"Resumen de inscripción validado localmente para Clarendon Language Institute (muestra). Conecte un webhook de admisiones en vivo antes del lanzamiento.","Executive dossier request validated locally for Aethelgard Executive Academy (Sample). Connect a live CRM endpoint before launch.":"Solicitud de expediente ejecutivo validada localmente para Aethelgard Executive Academy (muestra). Conecte un punto final de CRM en vivo antes del lanzamiento.","Executive nomination validated locally for Aethelgard Executive Academy (Sample).":"Nominación ejecutiva validada localmente para Aethelgard Executive Academy (muestra).","Placement diagnostic request validated locally for LinguaBridge Studio (Sample).":"Solicitud de diagnóstico de ubicación validada localmente para LinguaBridge Studio (muestra).","Quick placement check validated locally for LinguaBridge Studio (Sample). Visit placement-test.html for full scheduling.":"Comprobación de ubicación rápida validada localmente para LinguaBridge Studio (muestra). Visite placement-test.html para conocer la programación completa."},"fi":{"Demo prospectus request recorded locally for Clarendon Language Institute (Sample). Connect a live admissions endpoint prior to launch.":"Esittelyesitepyyntö tallennettu paikallisesti Clarendon Language Institutelle (näyte). Yhdistä reaaliaikainen pääsypäätepiste ennen käynnistämistä.","Enrolment brief validated locally for Clarendon Language Institute (Sample). Connect a live admissions webhook before launch.":"Ilmoittautumistiedot vahvistettu paikallisesti Clarendon Language Institutelle (näyte). Yhdistä live-haku Webhook ennen julkaisua.","Executive dossier request validated locally for Aethelgard Executive Academy (Sample). Connect a live CRM endpoint before launch.":"Executive-aineistopyyntö validoitu paikallisesti Aethelgard Executive Academylle (näyte). Yhdistä toimiva CRM-päätepiste ennen käynnistämistä.","Executive nomination validated locally for Aethelgard Executive Academy (Sample).":"Executive-ehdokkuuden vahvistaminen paikallisesti Aethelgard Executive Academylle (näyte).","Placement diagnostic request validated locally for LinguaBridge Studio (Sample).":"Sijoittelun diagnostiikkapyyntö vahvistettiin paikallisesti LinguaBridge Studiolle (näyte).","Quick placement check validated locally for LinguaBridge Studio (Sample). Visit placement-test.html for full scheduling.":"Nopea sijoittelutarkistus vahvistettu paikallisesti LinguaBridge Studiolle (näyte). Katso täydelliset aikataulut osoitteesta placement-test.html."},"fr":{"Demo prospectus request recorded locally for Clarendon Language Institute (Sample). Connect a live admissions endpoint prior to launch.":"Demande de prospectus de démonstration enregistrée localement pour le Clarendon Language Institute (exemple). Connectez un point de terminaison d’admissions en direct avant le lancement.","Enrolment brief validated locally for Clarendon Language Institute (Sample). Connect a live admissions webhook before launch.":"Dossier d'inscription validé localement pour le Clarendon Language Institute (exemple). Connectez un webhook d'admission en direct avant le lancement.","Executive dossier request validated locally for Aethelgard Executive Academy (Sample). Connect a live CRM endpoint before launch.":"Demande de dossier exécutif validée localement pour Aethelgard Executive Academy (exemple). Connectez un point de terminaison CRM en direct avant le lancement.","Executive nomination validated locally for Aethelgard Executive Academy (Sample).":"Nomination exécutive validée localement pour Aethelgard Executive Academy (exemple).","Placement diagnostic request validated locally for LinguaBridge Studio (Sample).":"Demande de diagnostic de placement validée localement pour LinguaBridge Studio (exemple).","Quick placement check validated locally for LinguaBridge Studio (Sample). Visit placement-test.html for full scheduling.":"Vérification de placement rapide validée localement pour LinguaBridge Studio (exemple). Visitez placement-test.html pour la planification complète."},"fr-ca":{"Demo prospectus request recorded locally for Clarendon Language Institute (Sample). Connect a live admissions endpoint prior to launch.":"Demande de prospectus de démonstration enregistrée localement pour le Clarendon Language Institute (exemple). Branchez un point de terminaison d’admission en direct avant le lancement.","Enrolment brief validated locally for Clarendon Language Institute (Sample). Connect a live admissions webhook before launch.":"Dossier d'inscription validé localement pour le Clarendon Language Institute (exemple). Branchez un webhook d'admission en direct avant le lancement.","Executive dossier request validated locally for Aethelgard Executive Academy (Sample). Connect a live CRM endpoint before launch.":"Demande de dossier exécutif validée localement pour Aethelgard Executive Academy (exemple). Connectez un point de terminaison CRM en direct avant le lancement.","Executive nomination validated locally for Aethelgard Executive Academy (Sample).":"Nomination exécutive validée localement pour Aethelgard Executive Academy (exemple).","Placement diagnostic request validated locally for LinguaBridge Studio (Sample).":"Demande de diagnostic de placement validée localement pour LinguaBridge Studio (exemple).","Quick placement check validated locally for LinguaBridge Studio (Sample). Visit placement-test.html for full scheduling.":"Vérification de placement rapide validée localement pour LinguaBridge Studio (exemple). Visitez placement-test.html pour la planification complète."},"he":{"Demo prospectus request recorded locally for Clarendon Language Institute (Sample). Connect a live admissions endpoint prior to launch.":"בקשת תשקיף הדגמה נרשמה באופן מקומי עבור Clarendon Language Institute (דוגמה). חבר נקודת קצה קבלה חיה לפני ההשקה.","Enrolment brief validated locally for Clarendon Language Institute (Sample). Connect a live admissions webhook before launch.":"תקציר הרשמה מאומת מקומית עבור Clarendon Language Institute (דוגמה). חבר חיבור אינטרנט לכניסה חי לפני ההשקה.","Executive dossier request validated locally for Aethelgard Executive Academy (Sample). Connect a live CRM endpoint before launch.":"בקשת תיק מנהלים מאומתת באופן מקומי עבור האקדמיה למנהלים של Aethelgard (דוגמה). חבר נקודת קצה CRM חיה לפני ההשקה.","Executive nomination validated locally for Aethelgard Executive Academy (Sample).":"מועמדות למנהלים מאומתת באופן מקומי עבור האקדמיה המנהלת של Aethelgard (דוגמה).","Placement diagnostic request validated locally for LinguaBridge Studio (Sample).":"בקשת אבחון מיקום מאומתת באופן מקומי עבור LinguaBridge Studio (דוגמה).","Quick placement check validated locally for LinguaBridge Studio (Sample). Visit placement-test.html for full scheduling.":"בדיקת מיקום מהירה מאומתת באופן מקומי עבור LinguaBridge Studio (דוגמה). בקר ב-placement-test.html לתזמון מלא."},"hi":{"Demo prospectus request recorded locally for Clarendon Language Institute (Sample). Connect a live admissions endpoint prior to launch.":"क्लेरेंडन लैंग्वेज इंस्टीट्यूट (नमूना) के लिए स्थानीय स्तर पर डेमो प्रॉस्पेक्टस अनुरोध रिकॉर्ड किया गया। लॉन्च से पहले एक लाइव प्रवेश समापन बिंदु कनेक्ट करें।","Enrolment brief validated locally for Clarendon Language Institute (Sample). Connect a live admissions webhook before launch.":"क्लेरेंडन भाषा संस्थान (नमूना) के लिए स्थानीय स्तर पर मान्य नामांकन संक्षिप्त विवरण। लॉन्च से पहले एक लाइव प्रवेश वेबहुक कनेक्ट करें।","Executive dossier request validated locally for Aethelgard Executive Academy (Sample). Connect a live CRM endpoint before launch.":"ऐथेलगार्ड एक्जीक्यूटिव अकादमी (नमूना) के लिए स्थानीय स्तर पर कार्यकारी डोजियर अनुरोध को मान्य किया गया। लॉन्च से पहले एक लाइव सीआरएम एंडपॉइंट कनेक्ट करें।","Executive nomination validated locally for Aethelgard Executive Academy (Sample).":"एथेलगार्ड कार्यकारी अकादमी (नमूना) के लिए स्थानीय स्तर पर कार्यकारी नामांकन मान्य।","Placement diagnostic request validated locally for LinguaBridge Studio (Sample).":"लिंग्वाब्रिज स्टूडियो (नमूना) के लिए स्थानीय स्तर पर प्लेसमेंट डायग्नोस्टिक अनुरोध मान्य किया गया।","Quick placement check validated locally for LinguaBridge Studio (Sample). Visit placement-test.html for full scheduling.":"लिंग्वाब्रिज स्टूडियो (नमूना) के लिए स्थानीय स्तर पर मान्य त्वरित प्लेसमेंट जांच। पूर्ण शेड्यूलिंग के लिए placement-test.html पर जाएँ।"},"hu":{"Demo prospectus request recorded locally for Clarendon Language Institute (Sample). Connect a live admissions endpoint prior to launch.":"A Clarendon Language Institute helyben rögzített bemutató tájékoztató kérelme (minta). Az indítás előtt csatlakoztasson egy élő felvételi végpontot.","Enrolment brief validated locally for Clarendon Language Institute (Sample). Connect a live admissions webhook before launch.":"A Clarendon Language Institute számára helyileg érvényesített beiratkozási tájékoztató (minta). Indítás előtt csatlakoztasson egy élő felvételi webhookot.","Executive dossier request validated locally for Aethelgard Executive Academy (Sample). Connect a live CRM endpoint before launch.":"Vezetői dokumentációkérés helyben érvényesítve az Aethelgard Executive Academy számára (minta). Indítás előtt csatlakoztasson egy élő CRM-végpontot.","Executive nomination validated locally for Aethelgard Executive Academy (Sample).":"Helyben érvényesített vezetői jelölés az Aethelgard Executive Academy számára (minta).","Placement diagnostic request validated locally for LinguaBridge Studio (Sample).":"Az elhelyezésdiagnosztikai kérés helyben érvényesítve a LinguaBridge Studio számára (minta).","Quick placement check validated locally for LinguaBridge Studio (Sample). Visit placement-test.html for full scheduling.":"Gyors elhelyezés-ellenőrzés helyben érvényesítve a LinguaBridge Studio számára (minta). A teljes ütemezésért látogasson el a placement-test.html oldalra."},"id":{"Demo prospectus request recorded locally for Clarendon Language Institute (Sample). Connect a live admissions endpoint prior to launch.":"Permintaan prospektus demo direkam secara lokal untuk Institut Bahasa Clarendon (Contoh). Hubungkan titik akhir penerimaan langsung sebelum peluncuran.","Enrolment brief validated locally for Clarendon Language Institute (Sample). Connect a live admissions webhook before launch.":"Ringkasan pendaftaran divalidasi secara lokal untuk Clarendon Language Institute (Contoh). Hubungkan webhook penerimaan langsung sebelum peluncuran.","Executive dossier request validated locally for Aethelgard Executive Academy (Sample). Connect a live CRM endpoint before launch.":"Permintaan berkas eksekutif divalidasi secara lokal untuk Aethelgard Executive Academy (Contoh). Hubungkan titik akhir CRM langsung sebelum peluncuran.","Executive nomination validated locally for Aethelgard Executive Academy (Sample).":"Nominasi eksekutif divalidasi secara lokal untuk Aethelgard Executive Academy (Contoh).","Placement diagnostic request validated locally for LinguaBridge Studio (Sample).":"Permintaan diagnostik penempatan divalidasi secara lokal untuk LinguaBridge Studio (Contoh).","Quick placement check validated locally for LinguaBridge Studio (Sample). Visit placement-test.html for full scheduling.":"Pemeriksaan penempatan cepat divalidasi secara lokal untuk LinguaBridge Studio (Contoh). Kunjungi placement-test.html untuk penjadwalan penuh."},"it":{"Demo prospectus request recorded locally for Clarendon Language Institute (Sample). Connect a live admissions endpoint prior to launch.":"Richiesta di prospetto dimostrativo registrata localmente per il Clarendon Language Institute (esempio). Connetti un endpoint di ammissione in tempo reale prima del lancio.","Enrolment brief validated locally for Clarendon Language Institute (Sample). Connect a live admissions webhook before launch.":"Brief di iscrizione convalidato localmente per il Clarendon Language Institute (esempio). Connetti un webhook di ammissione in tempo reale prima del lancio.","Executive dossier request validated locally for Aethelgard Executive Academy (Sample). Connect a live CRM endpoint before launch.":"Richiesta di dossier esecutivo convalidata localmente per Aethelgard Executive Academy (esempio). Connetti un endpoint CRM live prima del lancio.","Executive nomination validated locally for Aethelgard Executive Academy (Sample).":"Nomina esecutiva convalidata localmente per l'Aethelgard Executive Academy (campione).","Placement diagnostic request validated locally for LinguaBridge Studio (Sample).":"Richiesta diagnostica di posizionamento convalidata localmente per LinguaBridge Studio (esempio).","Quick placement check validated locally for LinguaBridge Studio (Sample). Visit placement-test.html for full scheduling.":"Controllo rapido del posizionamento convalidato localmente per LinguaBridge Studio (esempio). Visita placement-test.html per la pianificazione completa."},"ja":{"Demo prospectus request recorded locally for Clarendon Language Institute (Sample). Connect a live admissions endpoint prior to launch.":"Clarendon Language Institute 用にローカルで記録されたデモ目論見書リクエスト (サンプル)。起動前にライブ アドミッション エンドポイントに接続します。","Enrolment brief validated locally for Clarendon Language Institute (Sample). Connect a live admissions webhook before launch.":"Clarendon Language Institute のローカルで検証された登録概要 (サンプル)。起動前にライブアドミッション Webhook を接続します。","Executive dossier request validated locally for Aethelgard Executive Academy (Sample). Connect a live CRM endpoint before launch.":"Aethelgard Executive Academy (サンプル) に関してローカルで検証されたエグゼクティブドシエリクエスト。起動前にライブ CRM エンドポイントに接続します。","Executive nomination validated locally for Aethelgard Executive Academy (Sample).":"Aethelgard Executive Academy (サンプル) の幹部候補がローカルで検証されました。","Placement diagnostic request validated locally for LinguaBridge Studio (Sample).":"LinguaBridge Studio (サンプル) に対してローカルで検証された配置診断リクエスト。","Quick placement check validated locally for LinguaBridge Studio (Sample). Visit placement-test.html for full scheduling.":"LinguaBridge Studio (サンプル) のクイック配置チェックがローカルで検証されました。完全なスケジュールについては、placement-test.html にアクセスしてください。"},"ko":{"Demo prospectus request recorded locally for Clarendon Language Institute (Sample). Connect a live admissions endpoint prior to launch.":"Clarendon Language Institute(샘플)에 대해 현지에서 기록된 데모 안내서 요청입니다. 출시 전에 실시간 입학 엔드포인트를 연결하세요.","Enrolment brief validated locally for Clarendon Language Institute (Sample). Connect a live admissions webhook before launch.":"Clarendon Language Institute(샘플)에 대해 현지에서 검증된 등록 개요. 출시 전에 실시간 입학 웹훅을 연결하세요.","Executive dossier request validated locally for Aethelgard Executive Academy (Sample). Connect a live CRM endpoint before launch.":"Aethelgard Executive Academy(샘플)에 대해 현지에서 검증된 임원 서류 요청. 출시 전에 라이브 CRM 엔드포인트를 연결하세요.","Executive nomination validated locally for Aethelgard Executive Academy (Sample).":"Aethelgard Executive Academy(샘플)에 대해 현지에서 검증된 임원 후보.","Placement diagnostic request validated locally for LinguaBridge Studio (Sample).":"LinguaBridge Studio(샘플)에 대해 로컬에서 검증된 배치 진단 요청입니다.","Quick placement check validated locally for LinguaBridge Studio (Sample). Visit placement-test.html for full scheduling.":"LinguaBridge Studio(샘플)에 대해 로컬에서 검증된 빠른 배치 확인. 전체 일정을 보려면 placement-test.html을 방문하세요."},"nl":{"Demo prospectus request recorded locally for Clarendon Language Institute (Sample). Connect a live admissions endpoint prior to launch.":"Demo-prospectusverzoek lokaal opgenomen voor Clarendon Language Institute (voorbeeld). Verbind vóór de lancering een eindpunt voor live opnames.","Enrolment brief validated locally for Clarendon Language Institute (Sample). Connect a live admissions webhook before launch.":"Inschrijvingsoverzicht lokaal gevalideerd voor Clarendon Language Institute (voorbeeld). Sluit vóór de lancering een webhook voor live-opnamen aan.","Executive dossier request validated locally for Aethelgard Executive Academy (Sample). Connect a live CRM endpoint before launch.":"Uitvoerend dossierverzoek lokaal gevalideerd voor Aethelgard Executive Academy (voorbeeld). Verbind vóór de lancering een live CRM-eindpunt.","Executive nomination validated locally for Aethelgard Executive Academy (Sample).":"Executive-nominatie lokaal gevalideerd voor Aethelgard Executive Academy (voorbeeld).","Placement diagnostic request validated locally for LinguaBridge Studio (Sample).":"Diagnostisch verzoek voor plaatsing lokaal gevalideerd voor LinguaBridge Studio (voorbeeld).","Quick placement check validated locally for LinguaBridge Studio (Sample). Visit placement-test.html for full scheduling.":"Snelle plaatsingscontrole lokaal gevalideerd voor LinguaBridge Studio (voorbeeld). Ga naar placement-test.html voor de volledige planning."},"no":{"Demo prospectus request recorded locally for Clarendon Language Institute (Sample). Connect a live admissions endpoint prior to launch.":"Forespørsel om demoprospekt registrert lokalt for Clarendon Language Institute (eksempel). Koble til et direkte opptaksendepunkt før lansering.","Enrolment brief validated locally for Clarendon Language Institute (Sample). Connect a live admissions webhook before launch.":"Påmeldingsskjema validert lokalt for Clarendon Language Institute (eksempel). Koble til en live opptakswebhook før lansering.","Executive dossier request validated locally for Aethelgard Executive Academy (Sample). Connect a live CRM endpoint before launch.":"Executive dossier-forespørsel validert lokalt for Aethelgard Executive Academy (prøve). Koble til et live CRM-endepunkt før lansering.","Executive nomination validated locally for Aethelgard Executive Academy (Sample).":"Ledernominasjon validert lokalt for Aethelgard Executive Academy (eksempel).","Placement diagnostic request validated locally for LinguaBridge Studio (Sample).":"Plasseringsdiagnoseforespørsel validert lokalt for LinguaBridge Studio (eksempel).","Quick placement check validated locally for LinguaBridge Studio (Sample). Visit placement-test.html for full scheduling.":"Rask plasseringssjekk validert lokalt for LinguaBridge Studio (prøve). Gå til placement-test.html for full planlegging."},"pl":{"Demo prospectus request recorded locally for Clarendon Language Institute (Sample). Connect a live admissions endpoint prior to launch.":"Żądanie prospektu demonstracyjnego zarejestrowane lokalnie dla Clarendon Language Institute (przykład). Połącz punkt końcowy przyjęć na żywo przed uruchomieniem.","Enrolment brief validated locally for Clarendon Language Institute (Sample). Connect a live admissions webhook before launch.":"Dokument rejestracyjny zatwierdzony lokalnie dla Clarendon Language Institute (przykład). Podłącz webhook przyjęć na żywo przed uruchomieniem.","Executive dossier request validated locally for Aethelgard Executive Academy (Sample). Connect a live CRM endpoint before launch.":"Żądanie dokumentacji wykonawczej zatwierdzone lokalnie dla Akademii Wykonawczej Aethelgard (Przykład). Połącz aktywny punkt końcowy CRM przed uruchomieniem.","Executive nomination validated locally for Aethelgard Executive Academy (Sample).":"Nominacja na stanowisko dyrektora wykonawczego zatwierdzona lokalnie dla Akademii Wykonawczej Aethelgard (przykład).","Placement diagnostic request validated locally for LinguaBridge Studio (Sample).":"Żądanie diagnostyki umiejscowienia zweryfikowane lokalnie dla LinguaBridge Studio (przykład).","Quick placement check validated locally for LinguaBridge Studio (Sample). Visit placement-test.html for full scheduling.":"Szybka kontrola rozmieszczenia sprawdzona lokalnie dla LinguaBridge Studio (przykład). Pełny harmonogram znajdziesz na stronie placement-test.html."},"pt":{"Demo prospectus request recorded locally for Clarendon Language Institute (Sample). Connect a live admissions endpoint prior to launch.":"Pedido de prospeto de demonstração registado localmente para Clarendon Language Institute (amostra). Ligue um endpoint de admissão ao vivo antes do lançamento.","Enrolment brief validated locally for Clarendon Language Institute (Sample). Connect a live admissions webhook before launch.":"Resumo de candidatura validado localmente para o Clarendon Language Institute (amostra). Ligue um webhook de admissões ao vivo antes do lançamento.","Executive dossier request validated locally for Aethelgard Executive Academy (Sample). Connect a live CRM endpoint before launch.":"Pedido de dossier executivo validado localmente à Aethelgard Executive Academy (Amostra). Ligue um endpoint de CRM ativo antes do lançamento.","Executive nomination validated locally for Aethelgard Executive Academy (Sample).":"Nomeação executiva validada localmente para Aethelgard Executive Academy (Amostra).","Placement diagnostic request validated locally for LinguaBridge Studio (Sample).":"Pedido de diagnóstico de posicionamento validado localmente para o LinguaBridge Studio (Amostra).","Quick placement check validated locally for LinguaBridge Studio (Sample). Visit placement-test.html for full scheduling.":"Verificação rápida de posicionamento validada localmente para o LinguaBridge Studio (Amostra). Visite placement-test.html para agendamento completo."},"pt-br":{"Demo prospectus request recorded locally for Clarendon Language Institute (Sample). Connect a live admissions endpoint prior to launch.":"Solicitação de prospecto de demonstração registrada localmente para Clarendon Language Institute (amostra). Conecte um endpoint de admissão ao vivo antes do lançamento.","Enrolment brief validated locally for Clarendon Language Institute (Sample). Connect a live admissions webhook before launch.":"Resumo de inscrição validado localmente para o Clarendon Language Institute (amostra). Conecte um webhook de admissões ao vivo antes do lançamento.","Executive dossier request validated locally for Aethelgard Executive Academy (Sample). Connect a live CRM endpoint before launch.":"Solicitação de dossiê executivo validado localmente para Aethelgard Executive Academy (Amostra). Conecte um endpoint de CRM ativo antes do lançamento.","Executive nomination validated locally for Aethelgard Executive Academy (Sample).":"Nomeação executiva validada localmente para Aethelgard Executive Academy (Amostra).","Placement diagnostic request validated locally for LinguaBridge Studio (Sample).":"Solicitação de diagnóstico de posicionamento validada localmente para LinguaBridge Studio (Amostra).","Quick placement check validated locally for LinguaBridge Studio (Sample). Visit placement-test.html for full scheduling.":"Verificação rápida de posicionamento validada localmente para LinguaBridge Studio (Amostra). Visite placement-test.html para agendamento completo."},"ro":{"Demo prospectus request recorded locally for Clarendon Language Institute (Sample). Connect a live admissions endpoint prior to launch.":"Solicitare de prospect demonstrativ înregistrată local pentru Clarendon Language Institute (Eșantion). Conectați un punct final de admitere live înainte de lansare.","Enrolment brief validated locally for Clarendon Language Institute (Sample). Connect a live admissions webhook before launch.":"Rezumat de înscriere validat la nivel local pentru Clarendon Language Institute (Eșantion). Conectați un webhook de admitere live înainte de lansare.","Executive dossier request validated locally for Aethelgard Executive Academy (Sample). Connect a live CRM endpoint before launch.":"Solicitare dosar executiv validată local pentru Aethelgard Executive Academy (Eșantion). Conectați un punct final CRM live înainte de lansare.","Executive nomination validated locally for Aethelgard Executive Academy (Sample).":"Nominalizare executiv validată la nivel local pentru Aethelgard Executive Academy (Eșantion).","Placement diagnostic request validated locally for LinguaBridge Studio (Sample).":"Solicitare de diagnostic de plasare validată local pentru LinguaBridge Studio (Eșantion).","Quick placement check validated locally for LinguaBridge Studio (Sample). Visit placement-test.html for full scheduling.":"Verificare rapidă a plasării validată local pentru LinguaBridge Studio (Eșantion). Accesați placement-test.html pentru o programare completă."},"ru":{"Demo prospectus request recorded locally for Clarendon Language Institute (Sample). Connect a live admissions endpoint prior to launch.":"Запрос на демонстрационный проспект, записанный локально для Института языка Кларендон (образец). Подключите действующую конечную точку приема до запуска.","Enrolment brief validated locally for Clarendon Language Institute (Sample). Connect a live admissions webhook before launch.":"Заявление о зачислении в Институт языка Кларендон, утвержденное на местном уровне (образец). Перед запуском подключите веб-перехватчик для приема в режиме реального времени.","Executive dossier request validated locally for Aethelgard Executive Academy (Sample). Connect a live CRM endpoint before launch.":"Запрос исполнительного досье подтвержден на местном уровне для Executive Academy Aethelgard (образец). Подключите действующую конечную точку CRM перед запуском.","Executive nomination validated locally for Aethelgard Executive Academy (Sample).":"Номинация на должность руководителя утверждена на местном уровне для Executive Academy Aethelgard (образец).","Placement diagnostic request validated locally for LinguaBridge Studio (Sample).":"Запрос на диагностику места размещения проверен локально для LinguaBridge Studio (пример).","Quick placement check validated locally for LinguaBridge Studio (Sample). Visit placement-test.html for full scheduling.":"Быстрая проверка размещения, проверенная локально для LinguaBridge Studio (образец). Посетите placement-test.html для получения полного расписания."},"sk":{"Demo prospectus request recorded locally for Clarendon Language Institute (Sample). Connect a live admissions endpoint prior to launch.":"Žiadosť o demo prospekt zaznamenaná lokálne pre Clarendon Language Institute (vzor). Pred spustením pripojte koncový bod živého prijímania.","Enrolment brief validated locally for Clarendon Language Institute (Sample). Connect a live admissions webhook before launch.":"Stručný popis zápisu potvrdený lokálne pre Clarendon Language Institute (vzor). Pred spustením pripojte živý vstupný webhook.","Executive dossier request validated locally for Aethelgard Executive Academy (Sample). Connect a live CRM endpoint before launch.":"Žiadosť o výkonnú dokumentáciu overená lokálne pre Aethelgard Executive Academy (vzor). Pred spustením pripojte živý koncový bod CRM.","Executive nomination validated locally for Aethelgard Executive Academy (Sample).":"Výkonná nominácia potvrdená lokálne pre Aethelgard Executive Academy (vzor).","Placement diagnostic request validated locally for LinguaBridge Studio (Sample).":"Požiadavka na diagnostiku umiestnenia overená lokálne pre LinguaBridge Studio (vzor).","Quick placement check validated locally for LinguaBridge Studio (Sample). Visit placement-test.html for full scheduling.":"Rýchla kontrola umiestnenia overená lokálne pre LinguaBridge Studio (vzor). Úplné plánovanie nájdete na stránke placement-test.html."},"sv":{"Demo prospectus request recorded locally for Clarendon Language Institute (Sample). Connect a live admissions endpoint prior to launch.":"Begäran om demoprospekt inspelad lokalt för Clarendon Language Institute (prov). Anslut en slutpunkt för live-antagning före lansering.","Enrolment brief validated locally for Clarendon Language Institute (Sample). Connect a live admissions webhook before launch.":"Anmälan valideras lokalt för Clarendon Language Institute (exempel). Anslut en live antagningswebhook före lansering.","Executive dossier request validated locally for Aethelgard Executive Academy (Sample). Connect a live CRM endpoint before launch.":"Begäran om verkställande underlag validerad lokalt för Aethelgard Executive Academy (prov). Anslut en live CRM-slutpunkt före lansering.","Executive nomination validated locally for Aethelgard Executive Academy (Sample).":"Executive nominering validerad lokalt för Aethelgard Executive Academy (prov).","Placement diagnostic request validated locally for LinguaBridge Studio (Sample).":"Begäran om placeringsdiagnostik validerad lokalt för LinguaBridge Studio (exempel).","Quick placement check validated locally for LinguaBridge Studio (Sample). Visit placement-test.html for full scheduling.":"Snabb placeringskontroll validerad lokalt för LinguaBridge Studio (prov). Besök placement-test.html för fullständig schemaläggning."},"th":{"Demo prospectus request recorded locally for Clarendon Language Institute (Sample). Connect a live admissions endpoint prior to launch.":"คำขอหนังสือชี้ชวนสาธิตที่บันทึกไว้ในเครื่องสำหรับ Clarendon Language Institute (ตัวอย่าง) เชื่อมต่อจุดสิ้นสุดการรับเข้าเรียนแบบสดก่อนที่จะเปิดตัว","Enrolment brief validated locally for Clarendon Language Institute (Sample). Connect a live admissions webhook before launch.":"ข้อมูลสรุปการลงทะเบียนได้รับการตรวจสอบภายในท้องถิ่นสำหรับ Clarendon Language Institute (ตัวอย่าง) เชื่อมต่อเว็บฮุคการรับเข้าเรียนแบบสดก่อนเปิดตัว","Executive dossier request validated locally for Aethelgard Executive Academy (Sample). Connect a live CRM endpoint before launch.":"คำขอเอกสารผู้บริหารได้รับการตรวจสอบภายในเครื่องสำหรับ Aethelgard Executive Academy (ตัวอย่าง) เชื่อมต่อตำแหน่งข้อมูล CRM แบบสดก่อนเปิดตัว","Executive nomination validated locally for Aethelgard Executive Academy (Sample).":"การเสนอชื่อผู้บริหารได้รับการตรวจสอบแล้วในท้องถิ่นสำหรับ Aethelgard Executive Academy (ตัวอย่าง)","Placement diagnostic request validated locally for LinguaBridge Studio (Sample).":"คำขอวินิจฉัยตำแหน่งที่ได้รับการตรวจสอบภายในเครื่องสำหรับ LinguaBridge Studio (ตัวอย่าง)","Quick placement check validated locally for LinguaBridge Studio (Sample). Visit placement-test.html for full scheduling.":"การตรวจสอบตำแหน่งอย่างรวดเร็วได้รับการตรวจสอบภายในเครื่องสำหรับ LinguaBridge Studio (ตัวอย่าง) ไปที่ placement-test.html เพื่อดูกำหนดการทั้งหมด"},"tr":{"Demo prospectus request recorded locally for Clarendon Language Institute (Sample). Connect a live admissions endpoint prior to launch.":"Clarendon Dil Enstitüsü için yerel olarak kaydedilen demo broşür talebi (Örnek). Lansmandan önce canlı bir kabul uç noktasına bağlanın.","Enrolment brief validated locally for Clarendon Language Institute (Sample). Connect a live admissions webhook before launch.":"Clarendon Dil Enstitüsü için yerel olarak doğrulanmış kayıt özeti (Örnek). Lansmandan önce canlı bir kabul web kancası bağlayın.","Executive dossier request validated locally for Aethelgard Executive Academy (Sample). Connect a live CRM endpoint before launch.":"Aethelgard Executive Academy için yerel olarak doğrulanmış yönetici dosyası talebi (Örnek). Lansmandan önce canlı bir CRM uç noktası bağlayın.","Executive nomination validated locally for Aethelgard Executive Academy (Sample).":"Aethelgard Executive Academy (Örnek) için yerel olarak doğrulanan yönetici adaylığı.","Placement diagnostic request validated locally for LinguaBridge Studio (Sample).":"LinguaBridge Studio (Örnek) için yerel olarak doğrulanan yerleşim teşhis isteği.","Quick placement check validated locally for LinguaBridge Studio (Sample). Visit placement-test.html for full scheduling.":"LinguaBridge Studio (Örnek) için yerel olarak doğrulanan hızlı yerleştirme kontrolü. Tam planlama için placement-test.html adresini ziyaret edin."},"uk":{"Demo prospectus request recorded locally for Clarendon Language Institute (Sample). Connect a live admissions endpoint prior to launch.":"Запит на демонстраційний проспект, записаний локально для Clarendon Language Institute (зразок). Перед запуском підключіть живу кінцеву точку доступу.","Enrolment brief validated locally for Clarendon Language Institute (Sample). Connect a live admissions webhook before launch.":"Заява про реєстрацію, перевірена на місці для Clarendon Language Institute (зразок). Перед запуском підключіть живий вебхук вступу.","Executive dossier request validated locally for Aethelgard Executive Academy (Sample). Connect a live CRM endpoint before launch.":"Запит виконавчого досьє перевірено на місцевому рівні для Aethelgard Executive Academy (зразок). Перед запуском підключіть живу кінцеву точку CRM.","Executive nomination validated locally for Aethelgard Executive Academy (Sample).":"Номінація керівника, затверджена на місцевому рівні для Академії керівників Aethelgard (зразок).","Placement diagnostic request validated locally for LinguaBridge Studio (Sample).":"Запит на діагностику розміщення перевірено локально для LinguaBridge Studio (зразок).","Quick placement check validated locally for LinguaBridge Studio (Sample). Visit placement-test.html for full scheduling.":"Швидка перевірка розміщення перевірена локально для LinguaBridge Studio (зразок). Відвідайте placement-test.html для повного планування."},"vi":{"Demo prospectus request recorded locally for Clarendon Language Institute (Sample). Connect a live admissions endpoint prior to launch.":"Yêu cầu bản cáo bạch demo được ghi lại cục bộ cho Học viện Ngôn ngữ Clarendon (Mẫu). Kết nối điểm cuối tuyển sinh trực tiếp trước khi ra mắt.","Enrolment brief validated locally for Clarendon Language Institute (Sample). Connect a live admissions webhook before launch.":"Bản tóm tắt đăng ký được xác nhận tại địa phương cho Học viện Ngôn ngữ Clarendon (Mẫu). Kết nối webhook tuyển sinh trực tiếp trước khi ra mắt.","Executive dossier request validated locally for Aethelgard Executive Academy (Sample). Connect a live CRM endpoint before launch.":"Yêu cầu hồ sơ điều hành được xác thực cục bộ cho Học viện điều hành Aethelgard (Mẫu). Kết nối điểm cuối CRM trực tiếp trước khi khởi chạy.","Executive nomination validated locally for Aethelgard Executive Academy (Sample).":"Đề cử điều hành được xác thực tại địa phương cho Học viện điều hành Aethelgard (Mẫu).","Placement diagnostic request validated locally for LinguaBridge Studio (Sample).":"Yêu cầu chẩn đoán vị trí được xác thực cục bộ cho LinguaBridge Studio (Mẫu).","Quick placement check validated locally for LinguaBridge Studio (Sample). Visit placement-test.html for full scheduling.":"Kiểm tra vị trí nhanh được xác thực cục bộ cho LinguaBridge Studio (Mẫu). Hãy truy cập vào placement-test.html để biết lịch trình đầy đủ."},"zh-cn":{"Demo prospectus request recorded locally for Clarendon Language Institute (Sample). Connect a live admissions endpoint prior to launch.":"克拉伦登语言学院本地录制的演示招股说明书请求（样本）。在启动之前连接实时招生端点。","Enrolment brief validated locally for Clarendon Language Institute (Sample). Connect a live admissions webhook before launch.":"克拉伦登语言学院的注册简介（样本）已在当地验证。在启动前连接实时招生 Webhook。","Executive dossier request validated locally for Aethelgard Executive Academy (Sample). Connect a live CRM endpoint before launch.":"Aethelgard Executive Academy 本地验证的高管档案请求（样本）。在启动前连接实时 CRM 端点。","Executive nomination validated locally for Aethelgard Executive Academy (Sample).":"Aethelgard Executive Academy 的高管提名在当地经过验证（样本）。","Placement diagnostic request validated locally for LinguaBridge Studio (Sample).":"针对 LinguaBridge Studio（示例）进行本地验证的放置诊断请求。","Quick placement check validated locally for LinguaBridge Studio (Sample). Visit placement-test.html for full scheduling.":"针对 LinguaBridge Studio（示例）进行本地验证的快速放置检查。请访问placement-test.html 了解完整的安排。"},"zh-tw":{"Demo prospectus request recorded locally for Clarendon Language Institute (Sample). Connect a live admissions endpoint prior to launch.":"Clarendon 語言學院（範例）的示範招生簡章請求已在本地記錄。啟動前請連接實時招生端點。","Enrolment brief validated locally for Clarendon Language Institute (Sample). Connect a live admissions webhook before launch.":"Clarendon 語言學院（範例）的入學簡報已在本地驗證。啟動前請連接實時招生網路掛勾。","Executive dossier request validated locally for Aethelgard Executive Academy (Sample). Connect a live CRM endpoint before launch.":"Aethelgard 高級管理學院（範例）的行政檔案請求已在本地驗證。啟動前請連接實時 CRM 端點。","Executive nomination validated locally for Aethelgard Executive Academy (Sample).":"Aethelgard 高級管理學院（範例）的行政提名已在本地驗證。","Placement diagnostic request validated locally for LinguaBridge Studio (Sample).":"LinguaBridge 工作室（範例）的職位診斷請求已在本地驗證。","Quick placement check validated locally for LinguaBridge Studio (Sample). Visit placement-test.html for full scheduling.":"LinguaBridge 工作室（範例）的快速職位檢查已在本地驗證。請訪問 placement-test.html 以進行完整排程。"}};

  let sourceListPromise = null;
  const packCache = Object.create(null);
  const mapCache = Object.create(null);
  let activeLang = "en-gb";
  let activeDict = null;
  let tplObserver = null;
  let isTranslating = false;
  const origTextMap = new WeakMap();
  const lastAppliedMap = new WeakMap();
  const origAttrMap = new WeakMap();
  let origDocTitle = null;

  function norm(s) {
    return String(s || "").replace(/\s+/g, " ").trim();
  }

  function normLocale(raw) {
    if (!raw) return "en-gb";
    const c = String(raw).trim().toLowerCase().replace(/_/g, "-");
    if (BCP47[c]) return c;
    if (ALIASES[c]) return ALIASES[c];
    const base = c.split("-")[0];
    if (BCP47[base]) return base;
    if (ALIASES[base]) return ALIASES[base];
    return "en-gb";
  }

  function computeBasePrefix() {
    // Works from /templates/v4/ENTIU-*/index.html (../../../), /products/X.html (../), or root (./)
    const scripts = document.getElementsByTagName("script");
    for (let i = scripts.length - 1; i >= 0; i--) {
      const src = scripts[i].getAttribute("src") || "";
      const idx = src.indexOf("js/template-i18n.js");
      if (idx !== -1) return src.slice(0, idx);
    }
    const p = window.location.pathname || "";
    if (p.includes("/templates/v4/")) return "../../../";
    if (p.includes("/products/")) return "../";
    return "./";
  }

  const BASE = computeBasePrefix();

  function loadSourceList() {
    if (!sourceListPromise) {
      const cacheKey = "entiu_tpl_src_v42";
      try {
        const cached = sessionStorage.getItem(cacheKey);
        if (cached) {
          sourceListPromise = Promise.resolve(JSON.parse(cached));
          return sourceListPromise;
        }
      } catch (_) {}
      sourceListPromise = fetch(BASE + "locales/templates/source.json?v=4.2")
        .then(r => (r.ok ? r.json() : []))
        .then(arr => {
          try { sessionStorage.setItem(cacheKey, JSON.stringify(arr)); } catch (_) {}
          return arr;
        })
        .catch(() => []);
    }
    return sourceListPromise;
  }

  function loadLocaleMap(lang) {
    const lc = normLocale(lang);
    if (lc === "en-gb") return Promise.resolve(null);
    if (mapCache[lc]) return Promise.resolve(mapCache[lc]);
    if (packCache[lc]) return packCache[lc];

    const cacheKey = "entiu_tpl_pack_v42_" + lc;
    packCache[lc] = Promise.all([
      loadSourceList(),
      (function () {
        try {
          const cached = sessionStorage.getItem(cacheKey);
          if (cached) return Promise.resolve(JSON.parse(cached));
        } catch (_) {}
        return fetch(BASE + "locales/templates/" + lc + ".json?v=4.2")
          .then(r => (r.ok ? r.json() : null))
          .then(arr => {
            if (Array.isArray(arr)) {
              try { sessionStorage.setItem(cacheKey, JSON.stringify(arr)); } catch (_) {}
            }
            return arr;
          })
          .catch(() => null);
      })(),
    ]).then(([src, tgt]) => {
      if (!Array.isArray(src) || !Array.isArray(tgt)) return null;
      const m = new Map();
      const len = Math.min(src.length, tgt.length);
      for (let i = 0; i < len; i++) {
        const k = src[i];
        const v = tgt[i];
        if (typeof k === "string" && typeof v === "string" && v.trim()) {
          m.set(k, v);
          const nk = norm(k);
          if (nk && !m.has(nk)) m.set(nk, v);
        }
      }
      mapCache[lc] = m;
      return m;
    });
    return packCache[lc];
  }

  function applyDirectionAndFont(lang) {
    const lc = normLocale(lang);
    const isRtl = RTL_LOCALES.has(lc);
    document.documentElement.lang = BCP47[lc] || lc;
    document.documentElement.dir = isRtl ? "rtl" : "ltr";

    // Script font injection
    const fontUrl = FONT_URLS[lc];
    if (fontUrl && !document.querySelector('link[data-entiu-tpl-font="' + lc + '"]')) {
      const link = document.createElement("link");
      link.rel = "stylesheet";
      link.href = fontUrl;
      link.setAttribute("data-entiu-tpl-font", lc);
      document.head.appendChild(link);
    }

    // RTL helper stylesheet inside template (aligned with css/rtl.css)
    let rtlStyle = document.getElementById("entiu-tpl-rtl-style");
    if (isRtl) {
      if (!rtlStyle) {
        rtlStyle = document.createElement("style");
        rtlStyle.id = "entiu-tpl-rtl-style";
        rtlStyle.textContent = [
          'html[dir="rtl"] body { direction: rtl; text-align: right; font-family: "Noto Sans Arabic","Noto Sans Hebrew",system-ui,sans-serif; }',
          'html[dir="rtl"] .skip-link, html[dir="rtl"] .skip-to-main, html[dir="rtl"] .skip-main { left: auto !important; right: -9999px !important; }',
          'html[dir="rtl"] .skip-link:focus, html[dir="rtl"] .skip-to-main:focus, html[dir="rtl"] .skip-main:focus { left: auto !important; right: 1rem !important; }',
          'html[dir="rtl"] table th, html[dir="rtl"] table td, html[dir="rtl"] .text-left { text-align: right !important; }',
          'html[dir="rtl"] input[type="email"], html[dir="rtl"] input[type="tel"], html[dir="rtl"] input[type="url"], html[dir="rtl"] .f-mono, html[dir="rtl"] .font-mono, html[dir="rtl"] code, html[dir="rtl"] a[href^="mailto:"], html[dir="rtl"] a[href^="tel:"], html[dir="rtl"] .ltr-keep { direction: ltr; unicode-bidi: isolate; }',
          'html[dir="rtl"] input[type="email"], html[dir="rtl"] input[type="tel"], html[dir="rtl"] input[type="url"] { text-align: left; }',
        ].join("\n");
        document.head.appendChild(rtlStyle);
      }
    } else if (rtlStyle) {
      rtlStyle.remove();
    }

    // Responsive compound-word wrapping (<1024px) to prevent horizontal overflow on long non-English words
    if (!document.getElementById("entiu-tpl-wrap-style")) {
      const wrapStyle = document.createElement("style");
      wrapStyle.id = "entiu-tpl-wrap-style";
      wrapStyle.textContent = [
        "@media (max-width: 1023px) {",
        "  main h1, main h2, main h3, main h4, main h5, main h6,",
        "  main p, main li, main span, main label, main td, main th, main dt, main dd,",
        "  main figcaption, main blockquote, main div, header h1, header div, footer div, footer p, footer a {",
        "    overflow-wrap: anywhere;",
        "  }",
        "  .grid > *, .flex:not(nav) > *:not(.shrink-0):not(.whitespace-nowrap) {",
        "    min-width: 0;",
        "  }",
        "}",
      ].join("\n");
      document.head.appendChild(wrapStyle);
    }
  }

  function rewriteInternalLinks(lang) {
    const lc = normLocale(lang);
    document.querySelectorAll("a[href]").forEach(a => {
      const href = a.getAttribute("href") || "";
      if (!href || href.startsWith("#") || href.startsWith("mailto:") || href.startsWith("tel:") || href.startsWith("javascript:") || /^https?:\/\//i.test(href) || href.startsWith("//")) return;
      if (!/\.html($|\?|#)/i.test(href)) return;
      try {
        const hashIdx = href.indexOf("#");
        const hash = hashIdx >= 0 ? href.slice(hashIdx) : "";
        const beforeHash = hashIdx >= 0 ? href.slice(0, hashIdx) : href;
        const qIdx = beforeHash.indexOf("?");
        const pathPart = qIdx >= 0 ? beforeHash.slice(0, qIdx) : beforeHash;
        const queryPart = qIdx >= 0 ? beforeHash.slice(qIdx + 1) : "";
        const sp = new URLSearchParams(queryPart);
        sp.set("tpl_lang", lc);
        a.setAttribute("href", pathPart + "?" + sp.toString() + hash);
      } catch (_) {}
    });
  }

  const OBS_OPTS = { childList: true, subtree: true, characterData: true };

  function translateDOM(dict, lc) {
    if (!document.body) return;
    isTranslating = true;
    if (tplObserver) tplObserver.disconnect();
    try {
      if (origDocTitle === null) origDocTitle = document.title;
      if (!dict) {
        document.title = origDocTitle;
      } else {
        const nt = dict.get(norm(origDocTitle));
        document.title = nt || origDocTitle;
      }

      const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT, {
        acceptNode(node) {
          const p = node.parentElement;
          if (!p) return NodeFilter.FILTER_REJECT;
          const tag = p.tagName;
          if (tag === "SCRIPT" || tag === "STYLE" || tag === "NOSCRIPT" || tag === "SVG") {
            return NodeFilter.FILTER_REJECT;
          }
          return node.nodeValue && node.nodeValue.trim() ? NodeFilter.FILTER_ACCEPT : NodeFilter.FILTER_SKIP;
        },
      });

      const nodes = [];
      let cur;
      while ((cur = walker.nextNode())) nodes.push(cur);

      for (let i = 0; i < nodes.length; i++) {
        const node = nodes[i];
        if (!origTextMap.has(node)) {
          origTextMap.set(node, node.nodeValue);
        } else if (lastAppliedMap.has(node) && node.nodeValue !== lastAppliedMap.get(node)) {
          origTextMap.set(node, node.nodeValue);
        }
        const orig = origTextMap.get(node);
        let nextVal;
        if (!dict) {
          nextVal = orig;
        } else {
          const key = norm(orig);
          const tr = dict.get(key);
          if (tr) {
            const lead = (orig.match(/^\s*/) || [""])[0];
            const trail = (orig.match(/\s*$/) || [""])[0];
            nextVal = lead + tr + trail;
          } else {
            nextVal = orig;
          }
        }
        if (node.nodeValue !== nextVal) {
          node.nodeValue = nextVal;
        }
        lastAppliedMap.set(node, nextVal);
      }

      // Attributes: placeholder, aria-label, title, data-success-msg
      const attrNames = ["placeholder", "aria-label", "title", "data-success-msg"];
      const elems = document.querySelectorAll("[placeholder], [aria-label], [title], [data-success-msg]");
      const smap = SUCCESS_MSG_MAP[lc || activeLang] || null;
      for (let i = 0; i < elems.length; i++) {
        const el = elems[i];
        let saved = origAttrMap.get(el);
        if (!saved) {
          saved = {};
          for (let a = 0; a < attrNames.length; a++) {
            const attr = attrNames[a];
            if (el.hasAttribute(attr)) saved[attr] = el.getAttribute(attr);
          }
          origAttrMap.set(el, saved);
        }
        Object.keys(saved).forEach(attr => {
          const origVal = saved[attr];
          if (!dict && !(attr === "data-success-msg" && smap)) {
            el.setAttribute(attr, origVal);
          } else {
            const nk = norm(origVal);
            let tr = dict ? dict.get(nk) : null;
            if (!tr && attr === "data-success-msg" && smap) {
              tr = smap[nk] || smap[origVal] || null;
            }
            el.setAttribute(attr, tr || origVal);
          }
        });
      }
    } finally {
      isTranslating = false;
      if (tplObserver && document.body) {
        tplObserver.observe(document.body, OBS_OPTS);
      }
    }
  }

  function ensureMutationObserver() {
    if (tplObserver || typeof MutationObserver === "undefined" || !document.body) return;
    tplObserver = new MutationObserver((mutations) => {
      if (isTranslating) return;
      for (let i = 0; i < mutations.length; i++) {
        const m = mutations[i];
        if (m.type === "characterData" && m.target && m.target.nodeType === 3) {
          const prevApplied = lastAppliedMap.get(m.target);
          if (prevApplied !== undefined && m.target.nodeValue !== prevApplied) {
            origTextMap.set(m.target, m.target.nodeValue);
          }
        }
      }
      if (activeDict || (activeLang && activeLang !== "en-gb")) {
        translateDOM(activeDict, activeLang);
      }
    });
    tplObserver.observe(document.body, OBS_OPTS);
  }

  async function applyTemplateLanguage(lang) {
    const lc = normLocale(lang);
    activeLang = lc;
    const isTemplatePage = (window.location.pathname || "").includes("/templates/v4/");
    if (isTemplatePage) {
      applyDirectionAndFont(lc);
      rewriteInternalLinks(lc);
      const dict = await loadLocaleMap(lc);
      activeDict = dict;
      ensureMutationObserver();
      translateDOM(dict, lc);
      try {
        if (window.parent && window.parent !== window) {
          window.parent.postMessage({ type: "entiu:tpl_applied", lang: lc, count: dict ? dict.size : 0 }, "*");
        }
      } catch (_) {}
    } else {
      // On storefront pages (products/*.html, marketplace.html), only translate [data-tpl-str] nodes
      const dict = await loadLocaleMap(lc);
      document.querySelectorAll("[data-tpl-str]").forEach(el => {
        const orig = el.getAttribute("data-tpl-str") || "";
        if (!orig) return;
        el.textContent = (dict && dict.get(norm(orig))) || orig;
      });
    }
  }

  function detectInitialLang() {
    const sp = new URLSearchParams(window.location.search);
    const q = sp.get("tpl_lang") || sp.get("lang");
    if (q) return normLocale(q);
    try {
      const raw = localStorage.getItem("entiu_global_prefs_v4");
      if (raw) {
        const prefs = JSON.parse(raw);
        if (prefs.templateLocale) return normLocale(prefs.templateLocale);
        if (prefs.locale) return normLocale(prefs.locale);
      }
    } catch (_) {}
    try {
      const saved = localStorage.getItem("entiu_lang_v42");
      if (saved) return normLocale(saved);
    } catch (_) {}
    return "en-gb";
  }

  window.addEventListener("message", ev => {
    if (!ev || !ev.data || ev.data.type !== "entiu:tpl_lang") return;
    if (ev.data.lang) applyTemplateLanguage(ev.data.lang);
  });

  window.addEventListener("entiu:lang", ev => {
    const isTemplatePage = (window.location.pathname || "").includes("/templates/v4/");
    if (!isTemplatePage && ev && ev.detail && ev.detail.locale) {
      applyTemplateLanguage(ev.detail.locale);
    }
  });

  function boot() {
    const initLang = detectInitialLang();
    const isTemplatePage = (window.location.pathname || "").includes("/templates/v4/");
    if (isTemplatePage) {
      applyTemplateLanguage(initLang);
    } else {
      const storeLang =
        (global.EntiuGlobal && typeof global.EntiuGlobal.getState === "function" && global.EntiuGlobal.getState().locale) ||
        (global.EntiuLang && typeof global.EntiuLang.getLocale === "function" && global.EntiuLang.getLocale()) ||
        initLang;
      applyTemplateLanguage(storeLang);
    }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", boot);
  } else {
    boot();
  }

  global.EntiuTplI18n = {
    apply: applyTemplateLanguage,
    loadLocaleMap,
    normLocale,
    getActiveLang: () => activeLang,
  };
})(window);
