import os
import html

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEGAL_DIR = os.path.join(ROOT, "legal")
os.makedirs(LEGAL_DIR, exist_ok=True)

DOCS = [
    {
        "file": "terms.html",
        "title": "Terms and Conditions",
        "code": "ENTIU-LEG-01",
        "summary": "Core commercial agreement governing the purchase of ENTIU 6-page HTML5 template ZIP packages and optional Turnkey website setup, domain registration, and managed static hosting.",
        "sections": [
            ("1. Seller Identification & Contract Formation",
             "These Terms govern orders placed on entiu.store. The seller’s registered address is Flat 125, Pioneer Place, Pearl Drive, Birkenhead, CH42 1AE, United Kingdom. The seller’s legal name, company registration number, and VAT/tax status are pending confirmation. A binding contract forms only once Stripe confirms payment and ENTIU issues an order reference."),
            ("2. Distinct Product & Service Offerings",
             "A Template ZIP is a one-time purchase of downloadable website files for self-hosting. Check the listing for the project, included pages, language and licence before payment. The Turnkey package is a separate website setup and hosting service with an annual price. Check the amount, currency, included services and billing frequency displayed before committing to an order. The digital-download rules apply to the ZIP; cancellation of services is addressed separately in the Refund Policy and Cancellation Instructions."),
            ("3. Authoritative Pricing, Display Currencies & Taxes",
             "Storefront prices may be previewed in 33 currencies for transparency using reference cross-rates against the GBP baseline. Final settlement currency, exchange rate, and any applicable VAT or sales tax are confirmed on the Stripe Checkout page prior to payment."),
            ("4. Customer Responsibilities & Lawful Content",
             "Customers warrant that all logos, text, trademarks, and contact details supplied for customisation are accurate, lawful, and free of third-party intellectual property infringement."),
            ("5. Limitation of Liability & Statutory Rights",
             "Nothing in these Terms limits liability for fraud, death or personal injury caused by negligence, or mandatory statutory consumer protections in the customer's country of residence."),
        ],
    },
    {
        "file": "privacy.html",
        "title": "Privacy Policy (GDPR / UK GDPR)",
        "code": "ENTIU-LEG-02",
        "summary": "Explains what personal data ENTIU collects, lawful bases under GDPR/UK GDPR, sub-processors (Stripe, Cloudflare), retention schedules, international transfers, and user data rights.",
        "sections": [
            ("1. Data Controller & Privacy Contact",
             "ENTIU handles enquiries about personal data at legal@entiu.store and by post at Flat 125, Pioneer Place, Pearl Drive, Birkenhead, CH42 1AE, United Kingdom. See Company Information for the identity of the seller and data controller; the legal name is still awaiting confirmation."),
            ("2. Categories of Personal Data Processed",
             "We use your email address and a password hash to operate your account. We also process the order, contact and billing details you provide, language and currency preferences, support messages, project briefs and security logs. A company name and tax identifier may be supplied for business billing."),
            ("3. Lawful Bases for Processing",
             "Contract performance (Article 6(1)(b)) for order fulfillment, ZIP token issuance, and hosting; Legal obligation (Article 6(1)(c)) for tax and accounting retention; Legitimate interests (Article 6(1)(f)) for fraud prevention and security auditing; Consent (Article 6(1)(a)) for optional cookies and marketing communications."),
            ("4. Sub-Processors & Infrastructure",
             "Payments are processed exclusively by Stripe (ENTIU never stores full payment card numbers). Authentication, order state, and private ZIP archives are hosted on Cloudflare Workers, Cloudflare D1, and Cloudflare R2."),
            ("5. Your GDPR Rights (Access, Portability, Erasure)",
             "You may ask for access, correction, erasure, restriction or portability of your data, object to processing based on legitimate interests, or withdraw optional consent. Email legal@entiu.store even if you cannot sign in. Account and support data are retained as needed to provide the service and resolve disputes; billing records are retained for applicable accounting and tax duties. You may complain to ENTIU and to the UK Information Commissioner or the relevant local supervisory authority."),
        ],
    },
    {
        "file": "cookies.html",
        "title": "Cookie & Local Storage Policy",
        "code": "ENTIU-LEG-03",
        "summary": "Details strictly necessary cookies and browser storage used for authentication, shopping cart, and 34-language preferences, alongside opt-in controls for optional categories.",
        "sections": [
            ("1. Strictly Necessary Cookies & Storage",
             "ENTIU uses an HttpOnly, Secure, SameSite=Lax session cookie (entiu_sid) strictly for authenticated Client Portal and Admin sessions, alongside local browser storage for shopping cart contents (entiu_cart_v4), independent locale/currency preferences (entiu_global_prefs_v4), and consent records (entiu_consent_v1)."),
            ("2. Default Blocking of Optional Categories",
             "Optional functional, analytics, and marketing scripts remain blocked by default until you actively opt in via the ENTIU Cookie Consent Manager. Rejecting optional categories never impairs core browsing, previewing, or checkout."),
            ("3. Managing or Withdrawing Consent",
             "You may review or change your cookie preferences at any time by clicking 'Cookie Settings' in the footer or inside the Client Portal Settings tab. Consent changes take effect immediately."),
            ("4. Third-Party Payment Cookies",
             "When you proceed to Stripe Checkout, Stripe may set strictly necessary fraud-prevention cookies under Stripe's own privacy and cookie disclosures."),
        ],
    },
    {
        "file": "refunds.html",
        "title": "Refund Policy",
        "code": "ENTIU-LEG-04",
        "summary": "Clarifies refund eligibility for digital ZIP downloads, Turnkey customisation orders, domain registration fees, and defective or non-conforming deliverables.",
        "sections": [
            ("1. Digital Template ZIP Packages",
             "For UK and EU consumers the usual withdrawal period for a downloadable ZIP is 14 days from conclusion of the contract. Early supply affects that right only where the applicable conditions are met: you expressly request immediate supply, acknowledge the loss of the right once supply begins, supply actually begins, and the required contract confirmation is provided in a form you can keep. Payment or receipt of a link alone is not evidence of your agreement. If the file is faulty, incomplete or materially different from its description, contact support@entiu.store with the order reference and a description. Your statutory remedies remain available."),
            ("2. Turnkey Website Customisation Orders",
             "If you cancel before customisation work or domain registration begins, a full refund is issued. Once bespoke customisation has started, refunds are prorated fairly to reflect completed work unless the deliverable fails to conform to the agreed specification."),
            ("3. Third-Party Domain Registration Costs",
             "For a registered domain, contact support@entiu.store with your order reference so we can identify the registration and explain any transfer options and recoverable charges. Mandatory consumer rights continue to apply."),
            ("4. Refund Processing Timelines",
             "To withdraw, send a clear statement to legal@entiu.store or by post to the seller address on the Company Information page. Include enough information to identify the order. Where a statutory withdrawal applies, we reimburse using the original payment method within the applicable legal deadline, normally 14 days after notice. Your bank may take additional time to show the credit."),
        ],
    },
    {
        "file": "complaints.html",
        "title": "Complaints & Dispute Resolution Procedure",
        "code": "ENTIU-LEG-05",
        "summary": "Step-by-step formal procedure for submitting service, billing, technical, or legal complaints, expected response timelines, and escalation channels.",
        "sections": [
            ("1. How to Submit a Complaint",
             "Submit complaints via the Client Portal Support Tickets tab or by emailing support@entiu.store (commercial/technical) or legal@entiu.store (regulatory/data protection), citing your order reference (ENT-...) where applicable."),
            ("2. Acknowledgement & Investigation Timelines",
             "Target acknowledgement is within 2 business days, with a substantive written resolution target within 14 calendar days (or sooner where statutory consumer law prescribes a shorter deadline)."),
            ("3. Escalation & Alternative Dispute Resolution (ADR)",
             "If an issue remains unresolved after initial support review, you may request escalation to senior operations management. Consumers in the UK and EU retain full rights to access local trading standards, consumer protection bodies, or statutory courts."),
            ("4. Evidence Preservation",
             "ENTIU maintains immutable server-side audit logs of Stripe payment confirmations, download token issuance, and ticket timestamps to resolve disputes fairly and transparently."),
        ],
    },
    {
        "file": "license.html",
        "title": "Digital Product Licence Agreement",
        "code": "ENTIU-LEG-06",
        "summary": "Defines Standard Commercial Single-Site Licence rights, permitted modifications, prohibited resale/redistribution, and third-party open-licence media attribution.",
        "sections": [
            ("1. Grant of Standard Commercial Licence",
             "Upon confirmed payment, ENTIU grants a non-exclusive, worldwide, perpetual licence to use, modify, and publish the purchased 6-page template for one (1) business website or client project per purchased licence."),
            ("2. Permitted Uses",
             "You may edit all HTML5, CSS, JavaScript, copy, colours, logos, and layout sections, translate pages into additional languages, and self-host the resulting website on Cloudflare Pages, Netlify, GitHub Pages, or any private server."),
            ("3. Prohibited Uses (No Resale or Template Redistribution)",
             "You may not resell, sublicense, redistribute, or bundle the unmodified or lightly modified template source ZIP in competing template marketplaces, website builders, or public template repositories."),
            ("4. Bundled Photography & Third-Party Assets",
             "Each template ZIP includes a verified asset attribution manifest documenting open-licence photography (CC0 / Public Domain / CC BY / CC BY-SA or verified demo stock). Customers must preserve required attribution notices where applicable or replace demo photography with their own licensed images."),
        ],
    },
    {
        "file": "hosting-terms.html",
        "title": "Managed Static Hosting Terms",
        "code": "ENTIU-LEG-07",
        "summary": "Terms covering optional annual managed static hosting included with Turnkey packages, HTTPS TLS provisioning, bandwidth fairness, and off-boarding.",
        "sections": [
            ("1. Scope of Managed Static Hosting",
             "Turnkey annual plans include global CDN static website hosting with automated HTTPS TLS certificates for static HTML5, CSS, JS, and media assets. Dynamic server-side runtimes (PHP, SQL databases, email mailboxes) are outside static hosting scope unless separately contracted."),
            ("2. Fair-Use Traffic & Security Protections",
             "Managed hosting covers normal commercial business website traffic. ENTIU reserves the right to rate-limit or mitigate abusive bot floods, DDoS attacks, or malware payloads to protect platform stability."),
            ("3. Full Portability & Zero Lock-In",
             "You receive the full static source ZIP of your website and may migrate your site and domain to any external hosting provider at any time without exit penalties."),
            ("4. Suspension & Grace Period",
             "If an annual hosting renewal is not paid, ENTIU provides advance renewal reminders and a post-expiry grace period before suspending or decommissioning hosted files."),
        ],
    },
    {
        "file": "domain-terms.html",
        "title": "Domain Registration & Transfer Terms",
        "code": "ENTIU-LEG-08",
        "summary": "Explains eligible standard TLDs included in Turnkey packages, registrant accuracy duties, DNS configuration, renewal transparency, and EPP transfer-out rights.",
        "sections": [
            ("1. Eligible Standard TLDs",
             "Turnkey packages include registration of one available, non-premium standard domain for 1 year from eligible extensions such as .com, .co.uk, .pl, .de, .fr, .es, .it, and .eu. Registry-classified premium or aftermarket domains are excluded and quoted separately."),
            ("2. Registrant Accuracy & ICANN / Registry Rules",
             "Customers must provide accurate registrant contact information as required by ICANN and relevant country-code registry policies (e.g., Nominet for .uk, NASK for .pl, DENIC for .de)."),
            ("3. Domain Ownership & Transfer Out",
             "Customers remain the beneficial owner of their custom domain name. Upon request and subject to standard 60-day ICANN transfer locks after initial registration, ENTIU supplies the EPP authorisation code to transfer the domain to another registrar."),
            ("4. Expiry & Redemption Fees",
             "Failure to renew before domain expiry may place a domain into registry redemption, where external registry restoration fees apply. ENTIU sends clear reminders before expiry."),
        ],
    },
    {
        "file": "auto-renewal.html",
        "title": "Subscription & Auto-Renewal Disclosure",
        "code": "ENTIU-LEG-09",
        "summary": "Transparent disclosure of annual Turnkey renewals vs one-time ZIP purchases, advance reminder schedules, and one-click cancellation before renewal.",
        "sections": [
            ("1. One-Time ZIP vs Annual Turnkey Distinction",
             "Template ZIP purchases (£15 GBP baseline) are strictly one-time payments with zero recurring charges. Only Turnkey packages (£60/year GBP baseline) involve optional annual domain and managed hosting renewal."),
            ("2. Explicit Pre-Purchase Disclosure",
             "Where recurring annual billing is enabled via Stripe, the renewal frequency, amount, and cancellation instructions are disclosed clearly before checkout confirmation — never hidden in fine print."),
            ("3. Advance Renewal Reminders",
             "ENTIU targets sending renewal notifications at least 30 days and 7 days prior to any annual Turnkey renewal date, giving you ample time to renew, switch to self-hosting, or cancel."),
            ("4. No Hidden Exit Penalties",
             "Cancelling an annual Turnkey renewal stops future billing while allowing your site to remain live through the end of the already-paid annual period."),
        ],
    },
    {
        "file": "customization-terms.html",
        "title": "Turnkey Customisation & Brief Terms",
        "code": "ENTIU-LEG-10",
        "summary": "Defines what is included in the 24-hour Turnkey customisation package, customer brief requirements, revision limits, and out-of-scope custom engineering.",
        "sections": [
            ("1. Included Turnkey Customisation Scope",
             "Standard Turnkey setup inserts your supplied business name, logo, contact details, opening hours, service descriptions, city/address, Google Maps embed, and email enquiry form into your selected 6-page ENTIU template."),
            ("2. 24-Hour Turnaround Clock",
             "The 24-hour launch target begins once both (a) Stripe confirms payment and (b) ENTIU receives a complete, usable business brief and logo. Incomplete or delayed briefs pause the delivery clock."),
            ("3. Included Revision Round",
             "Each Turnkey order includes one post-preview text/image adjustment round within 7 days of delivery to correct factual details or minor layout tweaks."),
            ("4. Out-of-Scope Custom Engineering",
             "Bespoke web applications, custom e-commerce backends, third-party ERP integrations, or multi-brand redesigns are outside the £60/yr Turnkey scope and require a separate written quote."),
        ],
    },
    {
        "file": "acceptable-use.html",
        "title": "Acceptable Use Policy (AUP)",
        "code": "ENTIU-LEG-11",
        "summary": "Prohibits unlawful, fraudulent, phishing, malware, spam, and abusive use of ENTIU managed hosting, domains, templates, and support channels.",
        "sections": [
            ("1. Strictly Prohibited Activities",
             "Sites hosted or provisioned by ENTIU must not engage in phishing, credential harvesting, malware distribution, unlicensed financial scams, illegal goods trafficking, hate speech, CSAM, or intellectual property piracy."),
            ("2. Abuse & Security Reporting",
             "Security researchers and third parties may report abuse or vulnerabilities to security@entiu.store. Verified phishing or malware sites are suspended immediately."),
            ("3. Platform & API Integrity",
             "Automated scraping, brute-force authentication attacks, or attempting to bypass Cloudflare Worker rate limits, RBAC controls, or download token limits is strictly prohibited."),
            ("4. Enforcement Actions",
             "Violations may result in immediate hosting suspension, termination of managed services, and preservation of evidence for lawful authorities where required."),
        ],
    },
    {
        "file": "company.html",
        "title": "Company Information & Seller Identification",
        "code": "ENTIU-LEG-12",
        "summary": "Mandatory statutory seller imprint and official contact directory — legal entity registration fields are explicitly marked pending owner completion prior to live commercial launch.",
        "sections": [
            ("1. Statutory Seller Details (Pending Owner Completion)",
             "Brand & Storefront: ENTIU (entiu.store). Legal Entity Name: Pending owner legal entity input. Registered Address: Flat 125, Pioneer Place, Pearl Drive, Birkenhead, CH42 1AE, United Kingdom. Company Registration Number: Pending owner legal entity input. Tax / VAT ID: Pending owner legal entity input."),
            ("2. Official ENTIU Contact Channels",
             "General Enquiries: hello@entiu.store · Technical & Order Support: support@entiu.store · Sales: sales@entiu.store · Billing: billing@entiu.store · Legal & Privacy: legal@entiu.store · Security: security@entiu.store."),
            ("3. Pre-Launch Compliance Gate",
             "Commercial advertising and live public tax invoicing remain gated until the owner populates verified legal entity details and obtains qualified legal sign-off on all 18 draft policies."),
        ],
    },
    {
        "file": "consumer-rights.html",
        "title": "Statutory Consumer Rights Notice (UK / EU / Global)",
        "code": "ENTIU-LEG-13",
        "summary": "Plain-language summary of mandatory consumer rights under the UK Consumer Rights Act 2015, EU Consumer Rights Directive (2011/83/EU), and Digital Content Directive (2019/770).",
        "sections": [
            ("1. Digital Content Conformity",
             "Digital templates must match their published live demos, include all advertised 6 real subpages, and be free from broken local assets or undisclosed technical defects."),
            ("2. 14-Day Statutory Withdrawal Right & Digital Content Exception",
             "UK and EU consumers normally have 14 days to withdraw from a distance contract. For a ZIP, early supply affects that right only if the applicable consent, acknowledgement, supply and confirmation requirements are met. See the Refund Policy for the procedure. A claim for faulty or misdescribed content is separate from changing your mind."),
            ("3. Remedies for Non-Conformity",
             "If a delivered ZIP package or Turnkey site fails to conform to the contract, consumers are entitled to prompt repair/correction, price reduction, or refund in accordance with mandatory statutory remedies."),
            ("4. Non-Excludable Local Laws",
             "Where mandatory consumer laws in a customer's jurisdiction provide stronger protections than these draft summaries, those mandatory local laws prevail."),
        ],
    },
    {
        "file": "cancellation.html",
        "title": "Cancellation & Withdrawal Instructions",
        "code": "ENTIU-LEG-14",
        "summary": "Model withdrawal instructions and practical self-service steps for cancelling Turnkey subscriptions, pending customisation orders, or client portal accounts.",
        "sections": [
            ("1. Cancelling a Pending Turnkey Order",
             "To cancel a Turnkey order prior to customisation or domain registration, contact support@entiu.store or submit a Support Ticket inside the Client Portal citing your order reference (ENT-...)."),
            ("2. Cancelling Annual Turnkey Renewal",
             "Annual Turnkey renewals may be cancelled before the renewal billing date via Billing / Support. Cancellation prevents future charges without deleting your right to download your static source ZIP."),
            ("3. Model Withdrawal Statement (UK / EU Consumers)",
             "To withdraw from a ZIP order, email legal@entiu.store or write to the seller address on the Company Information page. For example: “I withdraw from my contract for the following digital product.” Identify the product and give your name, order date and order reference if available. A clear statement is sufficient; you do not have to use a particular form."),
            ("4. Account Closure vs Order Cancellation",
             "Closing or requesting GDPR erasure of your Client Portal account does not automatically transfer an active third-party domain; please request your domain transfer code first if you wish to keep the domain."),
        ],
    },
    {
        "file": "digital-delivery.html",
        "title": "Digital Content & ZIP Delivery Terms",
        "code": "ENTIU-LEG-15",
        "summary": "Technical delivery mechanics for paid template ZIPs via server-verified Stripe webhooks and time-limited Cloudflare R2 signed download tokens.",
        "sections": [
            ("1. Server-Side Payment Verification",
             "Download access is never granted solely by client-side redirects. Private download tokens are generated strictly after ENTIU's Cloudflare Worker verifies a signed Stripe checkout.session.completed webhook."),
            ("2. Expiring Signed Download Tokens",
             "Each paid template ZIP is issued a cryptographically random download token stored in Cloudflare D1 with a 7-day validity window and a maximum download cap (default 10 downloads) to prevent unauthorised link sharing."),
            ("3. ZIP Package Contents & Integrity",
             "Check the product listing and licence for the contents of your ZIP and the rights granted. If a link is missing, an archive will not open or a file differs from its description, contact support@entiu.store with the order reference, project and language. Never send your password or payment card details."),
            ("4. Re-Issuing Expired Download Links",
             "Authenticated customers whose 7-day download link has expired may request a fresh token via the Client Portal or support@entiu.store after order ownership verification."),
        ],
    },
    {
        "file": "sla.html",
        "title": "Service Availability & Support Targets (Draft)",
        "code": "ENTIU-LEG-16",
        "summary": "Honest, non-exaggerated operational availability goals and support response targets — explicitly distinguishing best-effort targets from contractual uptime guarantees.",
        "sections": [
            ("1. Zero Unverified Uptime Claims",
             "In accordance with ENTIU's honesty policy, we do not advertise fabricated uptime statistics or unbacked financial SLA credits on standard £60/yr Turnkey hosting plans."),
            ("2. Infrastructure Resilience",
             "Static websites hosted on Cloudflare edge infrastructure benefit from global CDN caching and automated TLS. Scheduled maintenance or upstream Cloudflare/registrar incidents are communicated transparently."),
            ("3. Support Response Targets",
             "Standard support enquiries via support@entiu.store or the Client Portal are targeted for response within 1–2 business days (Monday–Friday, excluding UK public holidays). Critical site-down or security issues are prioritised."),
            ("4. Customer Backup Responsibility",
             "Because every customer receives their complete static website ZIP archive, customers are encouraged to retain a local copy for independent disaster recovery."),
        ],
    },
    {
        "file": "dpa.html",
        "title": "Data Processing Addendum (DPA — B2B / GDPR Art. 28)",
        "code": "ENTIU-LEG-17",
        "summary": "Draft GDPR Article 28 Data Processing Addendum for business clients where ENTIU processes limited personal data on their behalf during Turnkey website setup or hosting.",
        "sections": [
            ("1. Roles of the Parties",
             "Where a business customer submits personal data of staff or clients for publication on a Turnkey website, the business customer acts as Data Controller and ENTIU acts as Data Processor solely to perform the contracted website setup and static hosting."),
            ("2. Documented Instructions & Confidentiality",
             "ENTIU processes customer-supplied content only according to documented order briefs and support tickets, and ensures personnel with admin access operate under strict role-based access control (RBAC) and audit logging."),
            ("3. Technical & Organisational Security Measures",
             "Controls include HTTPS/TLS encryption in transit, PBKDF2-SHA256 credential hashing, HttpOnly Secure cookies, optional admin MFA, Stripe HMAC-SHA256 webhook verification, and strict cross-account database isolation."),
            ("4. Sub-Processors & Breach Notification",
             "Authorised infrastructure sub-processors are Cloudflare (hosting, Workers, D1, R2) and Stripe (payment processing). Confirmed personal data breaches affecting processor data are notified to affected business clients without undue delay."),
        ],
    },
    {
        "file": "accessibility.html",
        "title": "Accessibility Statement (WCAG 2.2 AA Target)",
        "code": "ENTIU-LEG-18",
        "summary": "Documents ENTIU's accessibility engineering standards, automated WCAG AA contrast and keyboard checks, RTL support, known limitations, and accessibility feedback channel.",
        "sections": [
            ("1. Accessibility Commitment",
             "ENTIU is engineered toward WCAG 2.2 Level AA accessibility across our storefront, 60 multipage business templates, Client Portal, and 34-language interface (including full right-to-left layout support for Arabic and Hebrew)."),
            ("2. Implemented Accessibility Measures",
             "Measures include semantic HTML5 landmarks (header, nav, main, footer), meaningful heading hierarchies, verified image alt text, automated colour contrast testing (>= 4.5:1 normal text, >= 3.0:1 large text), responsive reflow down to 320px without horizontal overflow, and keyboard-accessible modals and controls."),
            ("3. Known Limitations & Ongoing Reviews",
             "Third-party embedded tools such as Stripe Checkout pages or external Google Maps iframes are governed by their respective providers' accessibility compliance. All newly added templates undergo automated quality-gate audits before publication."),
            ("4. Accessibility Feedback",
             "If you encounter any accessibility barrier on entiu.store or in a template package, please email support@entiu.store with the page URL and description so we can remediate it promptly."),
        ],
    },
]

def build_nav_list(current_file):
    items = []
    for d in DOCS:
        active = d["file"] == current_file
        cls = (
            "block rounded-lg bg-zinc-950 px-3 py-1.5 text-xs font-bold text-white"
            if active
            else "block rounded-lg px-3 py-1.5 text-xs font-semibold text-zinc-700 hover:bg-zinc-100 hover:text-zinc-950"
        )
        items.append(f'<a href="{d["file"]}" class="{cls}">{html.escape(d["title"])}</a>')
    return "\n            ".join(items)

def render_doc(doc):
    sections_html = []
    for heading, body in doc["sections"]:
        sections_html.append(
            f'      <section class="space-y-2">\n'
            f'        <h2 class="text-base font-extrabold text-zinc-950">{html.escape(heading)}</h2>\n'
            f'        <p class="text-sm leading-relaxed text-zinc-700">{html.escape(body)}</p>\n'
            f'      </section>'
        )
    sec_block = "\n".join(sections_html)
    sidebar_links = build_nav_list(doc["file"])

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{html.escape(doc["title"])} — ENTIU (Draft)</title>
  <meta name="robots" content="noindex, follow" />
  <link rel="icon" type="image/svg+xml" href="../favicon.svg" />
  <link rel="stylesheet" href="../css/entiu-tw.min.css?v=4.2" />
</head>
<body class="bg-[#f6f6f7] text-zinc-900 font-sans antialiased min-h-screen flex flex-col overflow-x-hidden">
  <header class="border-b border-zinc-200 bg-white">
    <div class="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-3 px-4 sm:px-6 py-4">
      <div class="flex items-center gap-3 min-w-0">
        <a href="../index.html" class="font-extrabold tracking-tight text-zinc-950">ENTIU<span class="text-zinc-700 font-semibold">.store</span></a>
        <span class="rounded-full bg-amber-100 px-2.5 py-0.5 text-[10px] font-bold uppercase text-amber-950">Legal Draft</span>
      </div>
      <div class="flex flex-wrap items-center gap-3 text-xs">
        <div id="globalMatrixSlot"></div>
        <a href="../index.html" data-t="nav_home" class="font-semibold text-zinc-700 hover:text-zinc-950">Home</a>
        <a href="../marketplace.html" data-t="nav_marketplace" class="font-semibold text-zinc-700 hover:text-zinc-950">Template Catalogue</a>
        <a href="../portal.html" data-t="nav_portal" class="rounded-full bg-zinc-950 px-3.5 py-1.5 font-bold text-white hover:bg-zinc-800 whitespace-nowrap">Client Portal</a>
      </div>
    </div>
  </header>

  <main class="mx-auto max-w-7xl w-full flex-1 px-4 sm:px-6 py-10 grid gap-8 lg:grid-cols-12 items-start">
    <aside class="lg:col-span-3 rounded-2xl border border-zinc-200 bg-white p-4 space-y-1">
      <div class="px-3 pb-2 text-[11px] font-extrabold uppercase tracking-wider text-zinc-700">Legal Drafts (18 Documents)</div>
      <nav aria-label="Legal documents directory" class="space-y-1">
            {sidebar_links}
      </nav>
    </aside>

    <article class="lg:col-span-9 space-y-6 min-w-0">
      <div class="rounded-2xl border border-amber-300 bg-amber-50 p-4 text-xs font-semibold text-amber-950 leading-relaxed">
        <strong>DRAFT — PENDING OWNER LEGAL REVIEW ({html.escape(doc["code"])}, v1.1):</strong> This document is an operational draft prepared for ENTIU GLOBAL 4.2. Legal entity details and jurisdiction-specific clauses must be completed and reviewed by qualified legal counsel before live commercial activation.
      </div>

      <div class="rounded-2xl border border-zinc-200 bg-white p-6 sm:p-8 space-y-6">
        <header class="border-b border-zinc-200 pb-5">
          <div class="text-[11px] font-mono font-bold uppercase text-zinc-700">{html.escape(doc["code"])} · ENTIU GLOBAL 4.2</div>
          <h1 class="mt-1 text-2xl sm:text-3xl font-extrabold tracking-tight text-zinc-950">{html.escape(doc["title"])}</h1>
          <p class="mt-3 text-sm leading-relaxed text-zinc-700">{html.escape(doc["summary"])}</p>
        </header>

{sec_block}

        <section class="border-t border-zinc-200 pt-5 text-xs text-zinc-700 space-y-1">
          <div><strong>Legal &amp; Privacy Contact:</strong> <a href="mailto:legal@entiu.store" class="font-bold text-zinc-950 underline">legal@entiu.store</a> · <strong>Support:</strong> <a href="mailto:support@entiu.store" class="font-bold text-zinc-950 underline">support@entiu.store</a></div>
          <div>Status: <code>DRAFT — PENDING OWNER LEGAL REVIEW</code></div>
        </section>
      </div>
    </article>
  </main>

  <footer class="border-t border-zinc-200 bg-white mt-10">
    <div class="mx-auto max-w-7xl px-4 sm:px-6 py-6 flex flex-wrap items-center justify-between gap-4 text-xs text-zinc-700">
      <div>
        <span data-t="footer_copy">© 2026 ENTIU · entiu.store</span>
        · <span data-t="footer_contact">Contact:</span> <a href="mailto:legal@entiu.store" class="font-bold text-zinc-950 underline">legal@entiu.store</a>
      </div>
      <nav class="flex flex-wrap gap-3 items-center">
        <a href="terms.html" data-t="legal_terms" class="hover:text-zinc-950 underline">Terms</a>
        <a href="privacy.html" data-t="legal_privacy" class="hover:text-zinc-950 underline">Privacy Policy</a>
        <a href="cookies.html" data-t="legal_cookies" class="hover:text-zinc-950 underline">Cookies</a>
        <a href="refunds.html" data-t="legal_refunds" class="hover:text-zinc-950 underline">Refunds</a>
        <a href="license.html" data-t="legal_license" class="hover:text-zinc-950 underline">Licence</a>
        <a href="company.html" data-t="legal_company" class="hover:text-zinc-950 underline">Company Info</a>
        <button type="button" onclick="if(window.EntiuConsent)window.EntiuConsent.open()" data-t="legal_cookie_settings" class="font-bold text-zinc-950 underline cursor-pointer">Cookie Settings</button>
      </nav>
    </div>
  </footer>

  <script src="../js/lang-engine.js?v=4.2"></script>
  <script src="../js/global-matrix.js?v=4.2"></script>
  <script src="../js/consent.js?v=4.2"></script>
</body>
</html>
"""

for doc in DOCS:
    out_path = os.path.join(LEGAL_DIR, doc["file"])
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(render_doc(doc))

print(f"Created {len(DOCS)} distinct draft legal documents in legal/.")
