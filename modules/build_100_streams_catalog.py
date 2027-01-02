_NO_WIN_FLAG = getattr(__import__('subprocess'), 'CREATE_NO_WINDOW', 0)
import json
import os

ROOT = os.getcwd()

# WAVE 1: First 19 Core Production Revenue Streams (SaaS, High-Ticket B2B, Digital, Merch, Advisory)
WAVE_1_19 = [
    ("monday_saas_solo", "M.O.N.D.A.Y. Solo AI Companion Seat", "SaaS", 19900, "subscription", "month", "W1 // CORE SAAS", "Tethered desktop + mobile AI handler with persistent SQLite memory, neural voice, and daily automated briefs."),
    ("monday_saas_team", "M.O.N.D.A.Y. Team Operations Workspace (5 Seats)", "SaaS", 49900, "subscription", "month", "W1 // TEAM SAAS", "Multi-seat AI operations workspace with shared SOP memory, CRM lead tracking, and audit logs."),
    ("dfy_ai_agent_build", "Done-For-You Autonomous AI & Stripe Fulfillment Build", "B2B Build", 350000, "payment", None, "W1 // HIGH-TICKET B2B", "Complete custom Flask + Stripe checkout, automated license/ZIP fulfillment, and local AI daemon deployment."),
    ("agency_ops_retainer", "Monthly Automation & Funnel Ops Retainer", "B2B Retainer", 200000, "subscription", "month", "W1 // B2B RETAINER", "Ongoing workflow maintenance, funnel optimization, automated media batching, and priority engineering."),
    ("whitelabel_core_license", "White-Label SovereignCore Reseller License", "Enterprise License", 750000, "payment", None, "W1 // ENTERPRISE", "Commercial white-label rights to deploy and resell the SovereignCore automation stack under your agency brand."),
    ("api_automation_credits", "Hosted Webhook & Automated Dispatch Plan", "SaaS Micro-Tier", 9900, "subscription", "month", "W1 // AUTOMATION", "Automated order receipts, webhook telemetry logging, and scheduled asset delivery pipelines."),
    ("b2b_lead_enrichment_pack", "Verified Niche Agency Lead & Outreach Pack", "B2B Data", 29900, "payment", None, "W1 // B2B DATA", "Curated verified direct-email agency prospect list paired with high-converting outbound email frameworks."),
    ("creator_4d_render_pack", "Commercial 4D/5D/6D Polytope & Mobius Motion Pack", "Digital Assets", 7900, "payment", None, "W1 // CREATOR LICENSE", "Royalty-free 1080p/4K hypercube, tesseract, and Mobius looping visuals with commercial YouTube/TikTok rights."),
    ("oracle_merch_bundle", "Oracle 4D Collector Merch Bundle (Mug + Print Edition)", "Merchandise", 3999, "payment", None, "W1 // MERCH DROP", "Collector 11oz 4D Ceramic Mug (ORC-MUG-11W) bundled with limited-run Sovereign 4D desk print."),
    ("private_strategy_audit", "1-on-1 Local AI & Revenue Automation Architecture Audit", "Advisory", 49700, "payment", None, "W1 // ADVISORY", "60-minute deep-dive technical audit + custom deployment blueprint for private Ollama & Stripe automation."),
    ("creator_stack_turnkey", "Turnkey 4D/5D Creator Production & Auto-Publish Stack", "B2B Build", 150000, "payment", None, "W1 // CREATOR STACK", "Automated 4D/5D polytope rendering, voice synthesis, and YouTube Shorts/Full publishing pipeline."),
    ("pronode_enterprise_deploy", "Enterprise Pro_Node Multi-Client Sovereign Deployment", "Enterprise", 4999900, "payment", None, "W1 // PRO_NODE APEX", "Dedicated multi-client Pro_Node AI cluster, white-label CRM, ACH/Stripe treasury, and 90-day engineering SLA."),
    ("vault_4d_monthly_sub", "Oracle 4D Vault Unlimited Monthly Membership", "Subscription", 1500, "subscription", "month", "W1 // VAULT SUB", "Monthly unlimited access to 30-min 4D/5D transmissions, 432Hz audio masters, and weekly drops."),
    ("asset_pack_starter_15", "Oracle 4D Starter Visual & Audio Asset Pack", "Digital Assets", 1500, "payment", None, "W1 // STARTER PACK", "Instant digital download pack of looping 4D tesseract backgrounds and ambient 432Hz soundscapes."),
    ("aura49_premium_transmission", "Aura 49 Personalized Audio-Visual Transmission Suite", "Digital Product", 4900, "payment", None, "W1 // DIGITAL FLAGSHIP", "Automated custom-fulfilled 4D holographic reading, PDF reflection workbook, and 432Hz audio session."),
    ("orcl_deck_gold_foil", "Oracle Systems Collector Gold-Foil 10-Card Physical Deck", "Merchandise", 4900, "payment", None, "W1 // COLLECTOR DECK", "Limited-edition matte obsidian & gold-foil collector card deck with digital vault companion code."),
    ("orcl_hoodie_5d_obsidian", "Sovereign 5D Obsidian & Gold Heavyweight Hoodie", "Merchandise", 6800, "payment", None, "W1 // APPAREL", "Heavyweight fleece obsidian hoodie featuring 5D Penteract geometric schematic print."),
    ("orcl_tee_sun_4d", "The Sun 4D Softstyle Unisex Collector Tee", "Merchandise", 3499, "payment", None, "W1 // APPAREL", "300-DPI 4D geometric artwork printed on ultra-soft ringspun cotton."),
    ("orcl_deskmat_astrolabe", "Celestial Astrolabe XL Studio & Command Desk Mat", "Merchandise", 3400, "payment", None, "W1 // STUDIO GEAR", "Extended stitched-edge command center desk mat with engraved polytope coordinates."),
]

# WAVE 2: Following 30 Growth, Vertical AI, SaaS & B2B Automation Streams (Streams 20-49)
WAVE_2_30 = [
    ("ai_receptionist_smb", "24/7 Local AI Voice & SMS Receptionist Agent", "Vertical AI", 29900, "subscription", "month", "W2 // VERTICAL AI", "Automated inbound lead qualification, booking, and FAQ handler for local service businesses."),
    ("law_firm_intake_ai", "Private On-Prem Legal Intake & Document Triage AI", "Vertical AI", 79900, "subscription", "month", "W2 // LEGAL AI", "Zero-cloud-leakage local Ollama intake classifier and client consultation scheduler for law offices."),
    ("dental_med_recall_bot", "Clinic Patient Recall & Appointment Reactivation Engine", "Vertical AI", 39900, "subscription", "month", "W2 // HEALTHCARE OPS", "Automated follow-up sequences that rebook lapsed patients and fill open calendar slots."),
    ("real_estate_lead_swarm", "Real Estate Buyer/Seller Speed-to-Lead AI Swarm", "Vertical AI", 34900, "subscription", "month", "W2 // REAL ESTATE", "Instant multi-channel response, property matching, and showing scheduler for brokerages."),
    ("hvac_dispatch_ai", "Home Services & HVAC Emergency Dispatch Automation", "Vertical AI", 24900, "subscription", "month", "W2 // TRADES AI", "Missed-call text-back, job quoting intake, and automated technician dispatch routing."),
    ("ecom_cart_recovery_ai", "E-Commerce Abandoned Cart & VIP Win-Back Engine", "SaaS", 19900, "subscription", "month", "W2 // ECOM SAAS", "Behavior-triggered email/webhook recovery sequences tied directly to Stripe & Shopify events."),
    ("stripe_webhook_guard", "Stripe Managed Payments & Auto-Fulfillment Micro-SaaS", "SaaS", 14900, "subscription", "month", "W2 // FINTECH OPS", "Turnkey signature-verified webhook listener, SQLite order ledger, and instant license key issuer."),
    ("youtube_shorts_factory", "Autonomous YouTube Shorts & Long-Form Render Factory", "Creator SaaS", 24900, "subscription", "month", "W2 // MEDIA ENGINE", "Batch video rendering, metadata SEO optimization, and scheduled OAuth auto-publishing."),
    ("podcast_repurpose_ai", "Podcast-to-30-Clips AI Repurposing Pipeline", "Creator SaaS", 19900, "subscription", "month", "W2 // CONTENT OPS", "Turns long-form audio/video into 30 vertical shorts, transcripts, and newsletter summaries."),
    ("cold_email_warmup_ops", "B2B Outbound Deliverability & Multi-Touch Sequence Ops", "B2B SaaS", 29900, "subscription", "month", "W2 // OUTBOUND OPS", "Automated niche targeting, 4-touch cadence management, and reply classification."),
    ("crm_dedupe_cleaner", "Automated Agency CRM Hygiene & Enrichment Engine", "B2B SaaS", 14900, "subscription", "month", "W2 // DATA OPS", "Nightly deduplication, email syntax validation, and deal-stage scoring for SQLite/HubSpot CRMs."),
    ("local_ollama_rig_setup", "Private Hardware Ollama + RTX Local LLM Deployment", "DFY Service", 125000, "payment", None, "W2 // DFY INFRA", "Remote turnkey installation of quantized local LLMs, voice HUD, and zero-fee inference APIs."),
    ("termux_mobile_command", "Android Termux Mobile AI Command & Telemetry Kit", "Digital Kit", 9700, "payment", None, "W2 // MOBILE OPS", "Complete Termux + GitHub + Python telematics deployment scripts for pocket AI control."),
    ("powershell_autopilot_kit", "Windows PowerShell Self-Healing Watchdog & Backup Vault", "Digital Kit", 12900, "payment", None, "W2 // DEVOPS KIT", "Production PID-locked watchdogs, disaster recovery zip vaults, and Task Scheduler lockdown scripts."),
    ("cloudflare_tunnel_pack", "Zero-Port-Forward Cloudflare Tunnel Production Blueprint", "Digital Kit", 7900, "payment", None, "W2 // CLOUD OPS", "Expose local Flask/Ollama/Stripe apps publicly over HTTPS with auto-reconnect watchdogs."),
    ("webgl_hologram_sdk", "WebGL2 3D-10D Polytope & Hologram UI Component License", "Developer SDK", 39900, "payment", None, "W2 // DEV SDK", "Commercial source license for the GLSL 300 es 3D-10D Dekeract, Mobius, and FFT voice avatar engine."),
    ("neural_voice_bridge_sdk", "Edge-TTS + Web Audio FFT Lip-Sync Voice Bridge License", "Developer SDK", 19900, "payment", None, "W2 // VOICE SDK", "Drop-in Flask neural voice synthesis module with real-time frequency visualizer hooks."),
    ("bandit_optimizer_sdk", "Thompson Sampling Revenue & Offer Optimizer Engine", "Developer SDK", 29900, "payment", None, "W2 // ML SDK", "Self-learning multi-armed bandit Python module for continuous offer pricing & pitch optimization."),
    ("agency_proposal_ai", "Automated B2B Proposal, SOW & Stripe Invoice Generator", "B2B SaaS", 17900, "subscription", "month", "W2 // SALES OPS", "Generates tailored PDF/text proposals and live Stripe payment links in 30 seconds."),
    ("seo_landing_swarm", "Programmatic Local SEO Landing Page Generator (50 Pages)", "B2B Build", 149900, "payment", None, "W2 // SEO ENGINE", "Automated niche landing page deployment with embedded Stripe checkout and UTM analytics."),
    ("utm_attribution_hub", "Multi-Channel UTM & Revenue Attribution Dashboard", "SaaS", 8900, "subscription", "month", "W2 // ANALYTICS", "Tracks every click from YouTube, social, and email straight through to verified Stripe net revenue."),
    ("crypto_market_scanner", "Automated CCXT Multi-Exchange Volatility Alert Scanner", "Fintech Tool", 14900, "subscription", "month", "W2 // MARKET DATA", "Real-time CCXT spread, volume anomaly, and breakout telemetry alerts (analytics/alerts only)."),
    ("treasury_tax_ledger", "Small-Business Stripe-to-Ledger Tax Reserve Automator", "Fintech SaaS", 12900, "subscription", "month", "W2 // TREASURY", "Automated weekly net-revenue reconciliation, tax-reserve calculation, and CSV export."),
    ("saas_mvp_sprint_7day", "7-Day Turnkey Micro-SaaS MVP Build & Launch Sprint", "B2B Build", 450000, "payment", None, "W2 // MVP SPRINT", "End-to-end Flask/Next.js + Stripe + Render cloud deployment ready to accept live cards in 7 days."),
    ("animation_studio_4d_pack", "Studio-Grade 4K 4D-10D Geometric VFX & Reels Pack", "B2B Assets", 49900, "payment", None, "W2 // STUDIO VFX", "Extended commercial license for animation & reels studios (Motionvillee-tier agency production pack)."),
    ("podcast_intro_sonic_pack", "432Hz Sci-Fi & Holographic Sonic Branding Master Pack", "Digital Assets", 8900, "payment", None, "W2 // AUDIO ASSETS", "Royalty-free futuristic intros, HUD chimes, and ambient beds with commercial broadcast rights."),
    ("tarot_creator_automation", "Done-For-You Metaphysical & Tarot Channel Autopilot", "DFY Service", 99700, "payment", None, "W2 // NICHE DFY", "Complete script generator, visual renderer, voice synthesizer, and merch store setup for creators."),
    ("b2b_saas_directory_list", "Verified 500-Agency Decision-Maker Direct Email Pack", "B2B Data", 49900, "payment", None, "W2 // DATA PACK", "Enriched, niche-segmented B2B agency prospect database with custom opening hooks."),
    ("github_cicd_rescue", "GitHub Actions + Render Cloud CI/CD Rescue & Hardening", "DFY Service", 59700, "payment", None, "W2 // DEVOPS DFY", "Fixes failing pipelines, upgrades deprecated runners, and configures zero-downtime cloud deploys."),
    ("monthly_ai_advisory_vip", "Founder Fractional AI Systems Architect Retainer", "Advisory", 150000, "subscription", "month", "W2 // FRACTIONAL CTO", "Bi-weekly architecture reviews, custom automation scripts, and priority Slack/email engineering."),
]

# WAVE 3: Final 50 Autonomous Scale, Syndication, Vertical & Enterprise Streams (Streams 50-99) + #100 Apex Flagship
WAVE_3_50_PLUS_1 = [
    ("auto_dealer_bdc_ai", "Auto Dealership BDC Lead Revival & Test-Drive Bot", "Vertical AI", 59900, "subscription", "month", "W3 // AUTO AI", "Reactivates dead dealership CRM leads and books showroom appointments automatically."),
    ("medspa_booking_engine", "MedSpa High-Ticket Treatment Concierge & Deposit Bot", "Vertical AI", 49900, "subscription", "month", "W3 // MEDSPA AI", "Qualifies cosmetic inquiries and collects Stripe booking deposits 24/7."),
    ("solar_roofing_qualifier", "Solar & Roofing Storm-Lead Qualification Engine", "Vertical AI", 44900, "subscription", "month", "W3 // SOLAR/ROOF", "Instant lead scoring, roof-check scheduling, and CRM pipeline automation."),
    ("fitness_coach_autopilot", "Online Fitness Coach Onboarding & Stripe Billing Suite", "Creator SaaS", 14900, "subscription", "month", "W3 // COACHING", "Automated recurring checkout, welcome intake, and weekly check-in reminders."),
    ("insurance_renewal_ai", "Insurance Agency Policy Renewal & Cross-Sell Bot", "Vertical AI", 39900, "subscription", "month", "W3 // INSURTECH", "Automated 30/15/7-day renewal check-ins and bundle quote triggers."),
    ("recruiting_candidate_ai", "Staffing Agency Resume Triage & Interview Scheduler", "Vertical AI", 59900, "subscription", "month", "W3 // HR TECH", "Local LLM candidate scoring against job specs with instant calendar booking."),
    ("ecommerce_ugc_script_ai", "DTC Brand 100-Ad Hook & UGC Script Generator Engine", "Marketing SaaS", 19900, "subscription", "month", "W3 // DTC GROWTH", "Produces data-backed ad variations and bandit-tested conversion angles weekly."),
    ("b2b_linkedin_content_ai", "Executive Ghostwriting & LinkedIn Authority Engine", "Marketing SaaS", 29900, "subscription", "month", "W3 // AUTHORITY", "Daily technical thought-leadership posts and inbound DM lead-magnet funnels."),
    ("newsletter_monetizer_kit", "Autonomous Niche Newsletter & Sponsor Booking Stack", "Creator SaaS", 12900, "subscription", "month", "W3 // MEDIA", "Automated weekly curation, subscriber segmentation, and Stripe sponsor slot checkout."),
    ("podcast_guest_pitch_bot", "Automated Podcast Guest Pitching & PR Outreach Engine", "PR Automation", 24900, "subscription", "month", "W3 // PR ENGINE", "Matches founders to relevant shows and runs polite 3-step booking follow-ups."),
    ("review_reputation_boost", "Local Business 5-Star Google Review Velocity Engine", "Local SaaS", 9900, "subscription", "month", "W3 // LOCAL SEO", "Post-service review request automation with private feedback routing."),
    ("airbnb_host_concierge", "Short-Term Rental AI Guest Concierge & Upsell Bot", "Hospitality AI", 17900, "subscription", "month", "W3 // HOSPITALITY", "24/7 guest Q&A plus automated late-checkout and local-experience Stripe upsells."),
    ("restaurant_vip_club_ai", "Restaurant VIP Text Club & Slow-Night Offer Engine", "Local SaaS", 14900, "subscription", "month", "W3 // LOCAL BIZ", "Automated loyalty triggers that drive repeat mid-week table bookings."),
    ("accounting_doc_chaser", "CPA & Bookkeeper Client Document Chaser Automation", "Vertical AI", 24900, "subscription", "month", "W3 // ACCOUNTING", "Polite automated reminders that collect monthly statements and receipts on time."),
    ("logistics_quote_bot", "Freight & Courier Instant Quote & Dispatch Intake AI", "Logistics AI", 49900, "subscription", "month", "W3 // LOGISTICS", "Parses shipment emails, generates structured quotes, and logs loads to SQLite."),
    ("saas_churn_defender", "SaaS Subscription Cancel-Flow & Dunning Recovery Engine", "SaaS", 19900, "subscription", "month", "W3 // RETENTION", "Recovers failed Stripe payments and offers dynamic pause/downgrade saves."),
    ("affiliate_swarm_portal", "Turnkey 30% Partner & Affiliate Payout Portal", "Growth SaaS", 14900, "subscription", "month", "W3 // PARTNERS", "Automated referral tracking links, attribution ledger, and monthly payout reports."),
    ("digital_license_vault", "Software & Digital Product License Key Vault API", "Dev SaaS", 7900, "subscription", "month", "W3 // LICENSING", "HMAC-signed license key generation, seat validation, and revocation API."),
    ("ai_sop_knowledge_base", "Private Company SOP & Employee Onboarding AI Brain", "Enterprise SaaS", 39900, "subscription", "month", "W3 // KNOWLEDGE", "Turns PDFs, docs, and playbooks into an instant local-hosted Q&A assistant."),
    ("competitor_price_radar", "Automated Competitor Pricing & Offer Change Monitor", "Data SaaS", 19900, "subscription", "month", "W3 // INTEL", "Daily change detection on competitor pricing pages with actionable positioning alerts."),
    ("grant_rfp_scanner_ai", "Government & Enterprise RFP Opportunity Scanner", "B2B Data", 34900, "subscription", "month", "W3 // GOVCON", "Filters new RFPs by NAICS/keywords and drafts compliance checklists automatically."),
    ("webinar_evergreen_funnel", "Automated Evergreen Webinar & High-Ticket Close Funnel", "DFY Build", 199700, "payment", None, "W3 // FUNNEL DFY", "Registration page, reminder cadence, replay room, and Stripe deposit checkout."),
    ("community_paid_access", "Paid Discord/Telegram Stripe Gatekeeper & Role Bot", "Creator SaaS", 6900, "subscription", "month", "W3 // COMMUNITY", "Grants/revokes private community access automatically on Stripe subscription events."),
    ("micro_course_delivery", "Turnkey Cohort & Digital Course Fulfillment Portal", "Creator SaaS", 9900, "subscription", "month", "W3 // EDTECH", "Automated drip delivery, certificate issuance, and upsell sequences."),
    ("youtube_thumbnail_lab", "AI High-CTR Thumbnail & Title Split-Testing Suite", "Creator SaaS", 7900, "subscription", "month", "W3 // YOUTUBE OPS", "Bandit-driven title and thumbnail rotation tied to live YouTube Analytics CTR."),
    ("tiktok_reels_syndicator", "Cross-Platform Vertical Video Syndication Scheduler", "Creator SaaS", 8900, "subscription", "month", "W3 // SOCIAL OPS", "Distributes rendered 9:16 assets with custom captions and bio-funnel CTAs."),
    ("print_on_demand_sync", "Automated Printify/Printful Order & Margin Router", "Ecom SaaS", 11900, "subscription", "month", "W3 // POD ENGINE", "Routes paid Stripe merch orders to lowest-cost POD fulfillment with margin tracking."),
    ("custom_3d_brand_pack", "Custom Bespoke 4D/5D Holographic Brand Identity Pack", "Agency Service", 125000, "payment", None, "W3 // BRANDING", "Custom-colored WebGL/4K polytope intro animations and brand visual kit."),
    ("voice_clone_branding", "Custom AI Brand Voice & Interactive Web Widget Build", "Agency Service", 149700, "payment", None, "W3 // VOICE BUILD", "Embeddable talking AI assistant widget for agency and SaaS homepages."),
    ("sqlite_cloud_backup_pro", "Automated Encrypted Multi-Cloud SQLite Disaster Vault", "DevOps SaaS", 5900, "subscription", "month", "W3 // BACKUP PRO", "Hourly integrity checks, encrypted snapshots, and 1-click bare-metal restore."),
    ("api_uptime_healer", "Self-Healing API Uptime Monitor & Auto-Restart Agent", "DevOps SaaS", 7900, "subscription", "month", "W3 // SRE AGENT", "Detects HTTP 5xx/timeouts, verifies syntax, restarts services, and logs root cause."),
    ("lead_magnet_builder_dfy", "Interactive Web Calculator & Lead Magnet Build", "B2B Build", 89700, "payment", None, "W3 // LEAD MAGNET", "Custom ROI calculator web app that captures emails and routes hot leads to CRM."),
    ("whitepaper_authority_kit", "AI-Assisted Industry Benchmark Report & Lead Funnel", "B2B Service", 99700, "payment", None, "W3 // B2B CONTENT", "Executive whitepaper + landing page + 5-email nurture sequence."),
    ("vip_agency_reseller_sub", "Active White-Label Agency Reseller Support & Updates", "Enterprise SaaS", 99900, "subscription", "month", "W3 // RESELLER MRR", "Monthly core engine upgrades, new vertical templates, and Tier-2 engineering support."),
    ("enterprise_sla_support", "24/7 Priority Enterprise Infrastructure & AI SLA", "Enterprise SaaS", 250000, "subscription", "month", "W3 // ENTERPRISE SLA", "Guaranteed response times, dedicated monitoring, and quarterly architecture scaling."),
    ("local_rag_document_pack", "Private Local RAG PDF/Contract Analyzer Blueprint", "Digital Kit", 14900, "payment", None, "W3 // AI BLUEPRINT", "Zero-API-cost local document indexing and citation Q&A starter codebase."),
    ("n8n_make_migration_dfy", "Zapier/Make-to-Python Self-Hosted Cost-Cut Migration", "B2B Build", 249700, "payment", None, "W3 // COST CUTTER", "Replaces $500+/mo Zapier/Make bills with owned, zero-per-task Python microservices."),
    ("stripe_checkout_audit", "Checkout Conversion & Stripe Managed Payments Audit", "Advisory", 29700, "payment", None, "W3 // CRO AUDIT", "Fixes tax_code/webhook failures and optimizes pricing tiers to lift checkout completion."),
    ("founder_os_dashboard", "Executive Founder Command HUD & Daily Brief Engine", "SaaS", 14900, "subscription", "month", "W3 // EXEC HUD", "Unified morning briefing combining Stripe net revenue, CRM replies, and system health."),
    ("b2b_case_study_engine", "Automated Client Win-to-Case-Study & Proof Generator", "Marketing SaaS", 12900, "subscription", "month", "W3 // SOCIAL PROOF", "Turns customer metrics into polished sales decks, testimonials, and outreach snippets."),
    ("cyber_hygiene_audit_smb", "Small-Business Secret Leak & Env Security Audit Kit", "Security Kit", 19700, "payment", None, "W3 // SECURITY", "Automated scanner for exposed API keys, .env leaks, and webhook signature vulnerabilities."),
    ("multi_currency_checkout", "Global Multi-Currency Digital Storefront Expansion", "B2B Build", 119700, "payment", None, "W3 // GLOBAL ECOM", "Localized Stripe Managed Payments setup with automatic tax code mapping worldwide."),
    ("ai_sales_call_scorer", "Sales Call Transcript Analyzer & Objection Playbook", "Sales SaaS", 19900, "subscription", "month", "W3 // SALES AI", "Scores recorded discovery calls locally and outputs tailored follow-up emails."),
    ("donor_nonprofit_funnel", "Nonprofit Recurring Donor & Automated Receipt Engine", "Vertical SaaS", 14900, "subscription", "month", "W3 // NONPROFIT", "Frictionless recurring Stripe donation portal with instant tax-deductible receipts."),
    ("event_ticket_vip_hub", "Live Event & Workshop Ticketing + Replay Upsell Hub", "Creator SaaS", 12900, "subscription", "month", "W3 // EVENTS", "Zero-platform-fee Stripe ticket checkout with automated attendee reminders."),
    ("merch_limited_drop_pack", "Oracle Systems Complete 5-Piece Collector Merch Vault", "Merchandise", 14900, "payment", None, "W3 // VIP MERCH", "Bundle containing Hoodie, 2 Tees, Collector Mug, and Gold-Foil 10-Card Deck."),
    ("prompt_engineering_vault", "Oracle Systems 500-Prompt B2B & Autonomous Ops Vault", "Digital Product", 4900, "payment", None, "W3 // PROMPT VAULT", "Battle-tested system prompts for local Ollama models, sales closing, and Python automation."),
    ("youtube_52week_blueprint", "52-Week Automated Faceless Channel Production System", "Digital Product", 9700, "payment", None, "W3 // CREATOR SYSTEM", "Full calendar, script structures, and batch rendering pipeline for a year of uploads."),
    ("private_build_workshop", "Live 2-Hour Private Team AI Automation Workshop", "Advisory", 99700, "payment", None, "W3 // WORKSHOP", "Hands-on training session teaching your team to deploy and operate local AI workflows."),
    ("sovereign_franchise_node", "Regional SovereignCore Territory Partner License", "Enterprise", 1500000, "payment", None, "W3 // TERRITORY", "Exclusive regional deployment rights, full 100-stream catalog, and direct founder onboarding."),
    ("oracle_apex_100_all_access", "Oracle Systems Apex All-Access 100-Stream Master Vault", "Enterprise Flagship", 2500000, "payment", None, "APEX // ALL 100 STREAMS", "Complete commercial source access to all 100 revenue streams, M.O.N.D.A.Y. v4.1 WebGL2 core, and bandit engine."),
]

def make_entry(idx, wave, row):
    sku, name, cat, price_cents, mode, interval, badge, desc = row
    return {
        "stream_id": idx,
        "wave": wave,
        "sku": sku,
        "name": name,
        "category": cat,
        "price_cents": price_cents,
        "mode": mode,
        "interval": interval,
        "tax_code": "txcd_10000000",
        "badge": badge,
        "desc": desc,
        "fulfillment": f"Verified Order #{idx:03d} ({name}): License key issued automatically via SovereignCore Vault. Onboarding & direct delivery routed through Toomer1980@gmail.com.",
    }

streams = []
i = 1
for row in WAVE_1_19:
    streams.append(make_entry(i, "WAVE_1_19", row)); i += 1
for row in WAVE_2_30:
    streams.append(make_entry(i, "WAVE_2_30", row)); i += 1
for row in WAVE_3_50_PLUS_1:
    streams.append(make_entry(i, "WAVE_3_50", row)); i += 1

catalog = {
    "org": "Oracle Systems LLC",
    "version": "4.0",
    "total_streams": len(streams),
    "waves": {
        "WAVE_1_19": len(WAVE_1_19),
        "WAVE_2_30": len(WAVE_2_30),
        "WAVE_3_50": len(WAVE_3_50_PLUS_1),
    },
    "streams": streams,
}

for rel in ("config/revenue_streams_100_catalog.json", "data/revenue_streams_100_catalog.json"):
    fp = os.path.join(ROOT, rel)
    os.makedirs(os.path.dirname(fp), exist_ok=True)
    with open(fp, "w", encoding="utf-8", newline="\n") as f:
        json.dump(catalog, f, indent=2)
    print(f"[OK] Wrote {rel} ({len(streams)} streams | W1={len(WAVE_1_19)}, W2={len(WAVE_2_30)}, W3={len(WAVE_3_50_PLUS_1)})")