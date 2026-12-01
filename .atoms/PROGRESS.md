# Progress

## Task Breakdown
- [x] Ordre des langues : EN, AR, ZH, RU, FR, PT, ES
- [x] Ajout de la 7e langue (Russe) + dictionnaire complet
- [x] Contenu multilingue des projets (titres/descriptions/jalons) dans les 7 langues
- [x] 4 nouveaux projets Pi Network (PiRemit, PiCredit, PiVault, PiGrid)
- [x] Localisation des projets côté backend (clés i18n traduites dans la couche API)
- [x] Amélioration ergonomique du menu (mega-menus + filtre rapide + sections mobiles repliables + accessibilité clavier)
- [x] Optimisation tokens : jalons factorisés en clés réutilisables `ms.*`
- [x] Lint + build final OK
- [x] Traduction des pages secondaires : Settings, Subscriptions, EcoNFT, Community
- [x] Traduction des pages du menu Communauté du pied de page : ApiDocs, Security, Reputation
- [x] Traduction des pages Badges et Notifications
- [x] Clés `set.*`, `sub.*`, `nft.*`, `com.*`, `bdg.*`, `ntf.*`, `adoc.*`, `sec.*`, `rep.*` présentes dans les 7 langues
- [x] Lint + build revalidés après traduction des pages secondaires

## Paiement Pi Network réel (U2A)
- [x] Flux serveur `/api/v1/pi-pay/approve|complete|cancel|status|config|test-stats|my-payments`
- [x] Vérification autoritaire via `GET /v2/payments/{payment_id}` (montant, direction, but, réseau, txid)
- [x] `PI_API_KEY` conservée exclusivement côté serveur
- [x] Idempotence : verrou consultatif transactionnel + `SELECT ... FOR UPDATE` + garde de statut
- [x] Complétion refusée sans approbation locale cohérente (but, projet, montant)
- [x] Cohérence `txid` SDK vs `transaction.txid` Pi vérifiée
- [x] Identité vérifiée : le `pi_uid` payeur doit appartenir au compte authentifié
- [x] Colonne `user_id` ajoutée au registre `pi_payments` via le schéma backend
- [x] Accès CRUD public à `pi_payments` remplacé par une lecture seule authentifiée
- [x] Faux paiement sandbox supprimé du frontend (Pi Browser obligatoire)
- [x] Page `/payment-test` (0.1 / 0.5 / 1.0 π), progression 5 testeurs, historique
- [x] Traductions paiement en EN, AR, ZH, RU, FR, PT, ES
- [x] `python -m py_compile` backend OK, `pnpm run lint` OK, `pnpm run build` OK
- [ ] Tests réels par 5 Pioneers distincts dans Pi Browser (action côté propriétaire de l'app)

## Correctif « Paiement expiré / développeur n'a pas approuvé » (2026-09-01)
Cause racine (3 défauts cumulés dans la fenêtre d'approbation de ~10 s du wallet Pi) :
- [x] `Pi.init({ sandbox })` était calculé sur le nom de domaine : `atlasphere-testnet.onrender.com` ne contenant ni `.pi` ni `mainnet`, le SDK démarrait en **sandbox à l'intérieur de Pi Browser** → le wallet réel n'a jamais reçu d'approbation valide. Corrigé : `sandbox = !isInPiBrowser()`.
- [x] `/approve` exigeait une session plateforme (`get_current_user` → 401) **et** un profil Pi déjà enregistré (→ 403). Un testeur externe était donc systématiquement refusé. Corrigé : le jeton d'accès Pi est accepté comme preuve d'identité (`uid` du token comparé au `user_uid` renvoyé par l'API Pi), avec liaison de profil automatique.
- [x] Les erreurs d'approbation/complétion étaient avalées côté frontend (`console.error` seulement) : le testeur ne voyait aucune cause. Corrigé : remontée du message serveur réel dans l'interface + enregistrement de l'annulation wallet.
- [x] Délai Pi Platform réduit de 20 s à 6 s pour échouer vite au lieu de dépasser la fenêtre du wallet.
- [x] Le jeton Pi est désormais obtenu **avant** l'ouverture du wallet, et transmis à `/approve` et `/complete`.
- [x] Complétion : la propriété du paiement est décidée sur le `pi_uid` renvoyé par Pi, plus sur l'identifiant de compte local.
- [x] `python -m py_compile` OK, `pnpm run lint` OK, `pnpm run build` OK
- [ ] Nouveau test réel dans Pi Browser à refaire par le testeur

## Conformité Pi SDK v2.0 (vérifiée 2026-09-03)
- [x] Script officiel chargé : `https://sdk.minepi.com/pi-sdk.js` dans `index.html`
- [x] `Pi.init({ version: '2.0', sandbox })` appelé une seule fois, Promise attendue avant tout autre appel
- [x] Mode réseau désormais **explicite et déterministe** via `VITE_PI_SANDBOX` (défaut `false` = paiements réels) ; suppression de la déduction par nom de domaine/user-agent qui provoquait un démarrage sandbox involontaire
- [x] `Pi.authenticate(scopes, onIncompletePaymentFound)` avec scopes `payments`, `username`, `wallet_address`
- [x] `onIncompletePaymentFound` implémenté : reprise d'un paiement annulé / à approuver / à compléter
- [x] `Pi.createPayment` avec les 4 callbacks obligatoires : `onReadyForServerApproval`, `onReadyForServerCompletion`, `onCancel`, `onError`
- [x] Vérification du token via `GET /v2/me`, paiements via `GET/POST /v2/payments/{id}[/approve|/complete]`
- [x] Détection Pi Browser fiabilisée : sonde `Pi.nativeFeaturesList()` (autoritaire) avec repli user-agent, au lieu du user-agent seul
- [x] Utilitaires natifs déclarés : `openShareDialog`, `openConversation`, `nativeFeaturesList`, `requestPermission`, `copyText`, `openUrlInSystemBrowser`, `Ads`
- [x] `pnpm run lint` OK, `pnpm run build` OK

## Accès administrateur
- [x] `VITE_ADMIN_USERNAMES=portraitart` configuré dans `app/frontend/.env`
- [x] Routes `/settings` et `/admin` réservées à ce compte Pi
- [x] Lint + build revalidés après configuration admin
- Note : hors Pi Browser, le nom d'utilisateur provient du compte du fournisseur d’hébergement, donc l'accès admin doit être testé connecté avec Pi.

## Audit i18n (textes FR en dur détectés)
34 pages + 8 composants contiennent encore des libellés FR en dur (~408 occurrences).
Priorité haute (pages liées au menu principal) : Settings, Subscriptions, ProjectTracking,
Predictions, EcoSensors, EcoNFT, QuadraticVoting, ClimateDashboard, CarbonCredits, EcoApi.

## Témoignages Pioneers
- [done] API sécurisée et table `pi_feedbacks`
- [done] Page multilingue `/feedback` avec note, commentaire, statistiques et mur public
- [done] Accès depuis la navigation et le pied de page
- [done] Validation backend, lint et build ; contrôle visuel automatisé indisponible (capture non générée)

## Correctif démarrage backend (2026-10-13)
- [done] Cause identifiée : `uvicorn main:app` lancé depuis `app/backend` ne pouvait pas résoudre `app.backend.*`
- [done] Démarrage aligné sur `app.backend.main:app` avec `PYTHONPATH` compatible paquet et modèles générés
- [done] Imports des routeurs Pi harmonisés et authentification optionnelle restaurée
- [done] Syntaxe shell, `py_compile`, import FastAPI et routes OpenAPI `/health`, `/api/v1/pi-pay/config`, `/api/v1/pi-feedback/list` validés

## Configuration wallet et pages juridiques (2026-10-13)
- [done] Adresse wallet Atlasphere configurée côté backend : `GA2JQ5C2QXIY3DRWCOYIAHYBEJFXLYURIG3XQD7G4HUZY4EPFPGA443G`
- [done] Anciennes routes SPA `/terms` et `/privacy` supprimées
- [done] Liens juridiques remplacés par `/terms.html` et `/privacy.html`
- [done] `py_compile`, lint et build validés

## Barre multilingue des pages juridiques (2026-10-14)
- [done] Barre supérieure ajoutée aux 20 pages Privacy et Terms
- [done] Accueil et 10 langues affichés avec drapeaux, langue active signalée
- [done] Navigation mobile horizontale, lint et build validés
- [done] Vérification directe de `/privacy.html` et contrôle des 20 fichiers compilés réussis

## Feuille de route marketing mondiale (2026-10-14)
- [done] Roadmap en 5 phases avec micro-tâches, durées et livrables
- [done] Briefs de 17 visuels répartis entre Pionniers, Fireside, professionnels, réseaux sociaux et Chat Pi
- [done] Storyboard anglais de 10 secondes pour formats vertical et horizontal
- [done] 10 publications bilingues et cadre complet de KPIs
- [done] Pseudo officiel uniformisé dans le livrable : `portraitart`

## Progress Log
- 2026-12-01 Alex : journalisation serveur des approbations Pi ajoutée — chaque tentative consigne uniquement le Payment ID, le rang/nombre total de tentatives, le statut HTTP amont ou la classe d’erreur de transport ; aucune clé API, aucun jeton ni en-tête sensible n’est enregistré. Pycompile, lint et build validés.
- 2026-12-01 Alex : capture réelle analysée — `/api/v1/pi-pay/approve` atteint correctement Atlasphere, mais Pi Platform renvoie un 502 Cloudflare amont. Approbation renforcée par une unique relance courte sur erreurs réseau ou HTTP 502/503/504, avec budget maximal compatible avec la fenêtre du wallet ; py_compile, lint et build validés.
- 2026-12-01 Alex : diagnostics d’échec paiement rendus persistants — panneau rouge lisible et défilable avec copie, phase, heure UTC, Payment ID, endpoint, statut HTTP, réponse backend, txid et indicateurs de transaction disponibles ; callbacks Testnet conservés sur `/api/v1/pi-pay/*`, py_compile, lint et build validés, artefacts statiques resynchronisés.
- 2026-11-29 Alex : cause racine Pi Platform corrigée — `api.testnet.minepi.com` est l’API Horizon et retourne 404 sur `/v2/payments`, alors que la documentation Pi impose `https://api.minepi.com/v2/payments/*` même avec `Pi.init({sandbox:true})`. Authentification, approbation et complétion backend basculées sur `api.minepi.com`; cycle simulé, py_compile, lint et build validés.
- 2026-11-29 Alex : ancien bundle `index-CrZOexYW.js` définitivement absent des artefacts locaux ; build frontend resynchronisé vers les fichiers statiques backend, les deux pointant désormais vers `index-1Rjo7-pQ.js`, sans référence obsolète restante.
- 2026-11-29 Alex : cause du timeout paiement confirmée et corrigée — `/api/payments/approve` était intercepté par la SPA et renvoyait le HTML de l’accueil (HTTP 200) au lieu d’atteindre FastAPI. Les quatre callbacks d’approbation/complétion, y compris la reprise, utilisent désormais `/api/v1/pi-pay/*`, routes réellement acheminées ; lint/build, OpenAPI, py_compile et cycle Pi Testnet simulé validés. Bundle corrigé `index-C6lDhhzk.js` encore à publier à la place de `index-CrZOexYW.js`.
- 2026-11-27 Alex : audit paiement Testnet finalisé — configuration publique active (`server_ready=true`, `network=testnet`, `sandbox=true`), latence config ~0,27–0,30 s ; approbation et complétion, y compris reprise d’un paiement incomplet, harmonisées sur le transport Atoms `/api/payments/*`. Cycle simulé Testnet validé avec `Authorization: Key`, `txid`, routes OpenAPI, py_compile, lint et build.
- 2026-11-27 Alex : séparation des environnements confirmée — `v118` réservée au Mainnet sur `https://atlasphere.onrender.com`, version actuelle réservée au Testnet sur `https://atlasphere.pub.atoms.world`; aucun partage d’URL ni de configuration Pi entre les deux.
- 2026-11-27 Alex : restauration `v118` auditée puis refusée comme non sûre — cette version appelle exclusivement Pi Mainnet (`https://api.minepi.com`), force `sandbox=false` dans Pi Browser, n’expose pas `/api/payments/approve` et effectue plusieurs vérifications/écritures avant l’approbation, donc risque le même timeout et casserait le Testnet. La version actuelle conserve le transport Atoms hérité de `v118` avec configuration Testnet et approbation rapide.
- 2026-11-27 Alex : timeout `pnpm install` corrigé — l’installation des 559 paquets avait terminé mais deux passes concurrentes de liaison s’étaient bloquées ; dépendances vérifiées, verrou `flock` et double contrôle Vite/ESLint ajoutés au démarrage, mode `--prefer-offline` activé. Lint/build réussis et aperçu démarré sans réinstallation, rendu validé sans écran blanc.
- 2026-11-26 Alex : vérificateur automatisé de publication ajouté — compare le bundle d’entrée et l’empreinte SHA-256 du service worker entre le build courant et un domaine configurable, puis échoue explicitement en cas de désynchronisation. Test réel réussi : bundle public `index-CrMe7c85.js` obsolète face à `index-DaXcVASD.js` et service worker différent, code de sortie 1.
- 2026-11-26 Alex : dépôt Mainnet `PORTRAITART1/Atlasphere` cloné en lecture seule et comparé au Remix Testnet — 54 routes identiques, page d’accueil, traductions, projets unifiés et quêtes identiques ; configuration Pi Testnet conservée, lint/build/py_compile validés. L’aperçu full-stack n’a pas été confirmé malgré un démarrage backend réussi puis arrêté par le service d’aperçu.
- 2026-11-26 Alex : écran vide public diagnostiqué — serveur, santé et bundles répondaient en 200, mais le service worker PWA `atlasphere-v2` pouvait servir un HTML obsolète incompatible avec les nouveaux bundles ; cache applicatif supprimé, worker désinscrit et purge automatique ajoutée au chargement.
- 2026-11-26 Alex : lenteur de mise à jour diagnostiquée — contexte Docker d’environ 3 Go incluant `node_modules`, deux builds frontend de 250 Mo, médias et archives ; ajout d’exclusions réduisant le contexte à ~56 Mo et Dockerfile multi-stage avec caches séparés pour pnpm/pip. Docker indisponible localement, validation d’image à effectuer par le déploiement Atoms.
- 2026-11-26 Alex : contact professionnel `contact@atlasphere.pub` ajouté comme lien cliquable dans le pied de page et dans les pages juridiques anglaises/françaises ; validation lint/build et rendu séparés.
- 2026-11-26 Alex : système de paiement Pi Testnet finalisé pour l’App ID Atlasphere — installation/build de déploiement alignés sur pnpm verrouillé, SDK en sandbox explicite, backend configuré par variables runtime Testnet, alias `/api/payments/approve|complete` réellement exposés, clé de validation synchronisée, py_compile, lint, build et routes OpenAPI validés ; test réel restant à effectuer par 5 comptes Pi distincts dans Pi Browser.
- 2026-10-18 Alex : audit final des captures 11:48 terminé — wallet bloqué sur « Préparation d’un paiement » avant confirmation, et aucune entrée serveur pour la tentative. Le transport utilise bien le client Atoms publié ; le dernier blocage était le handshake `/approve`, encore dépendant de vérifications d’identité et d’écritures locales avant de répondre au wallet. `/approve` est désormais limité à la lecture autoritaire du paiement et à l’approbation Pi immédiate ; identité, transaction, montant, projet, ledger et idempotence restent intégralement vérifiés dans `/complete` avant tout crédit. Test isolé 10 Pi réussi sans JWT/profil/ledger, py_compile validé ; publication requise pour appliquer le backend.
- 2026-10-18 Alex : cause racine du paiement identifiée sur la tentative `portraitart` de 11:47 — aucune ligne créée dans `pi_payments`, car les callbacks utilisaient `fetch` avec `Authorization`, header refusé par le préflight de la passerelle publique avant d’atteindre FastAPI. Tous les appels approve/complete/cancel et la reprise des paiements incomplets passent désormais par `client.apiCall.invoke`, conformément au contrat Atoms ; optimisation temporelle backend conservée. Py_compile, lint, build et rendu principal validés ; publication nécessaire avant le test réel Pi Browser.
- 2026-10-17 Alex : expiration wallet après 60 s corrigée à la source — endpoint public confirmé actif et configuré (réponse ~0,28 s), lecture du paiement et vérification du jeton Pi parallélisées, approbation Pi exécutée avant les écritures locales et timeout amont ramené à 4 s ; syntaxe backend validée. Publication requise pour appliquer ce backend optimisé en production.
- 2026-10-17 Alex : correction générale des paiements terminée — contributions 10/50/100 Pi raccordées au vrai wallet au lieu d’écritures directes, succès déclenché uniquement après complétion serveur, annulation et erreurs propagées, abonnements/premium normalisés et réseau d’audit aligné sur Mainnet ; py_compile, lint, build et rendu principal validés.
- 2026-10-17 Alex : correctif paiement Pi Mainnet terminé — flux frontend consolidé sur un seul appel d’approbation et de complétion via `/api/v1/pi-pay/*`, jeton Pi transmis, métadonnées normalisées (`purpose`, `project_id`), reprise des paiements incomplets alignée et financement configuré en `project_funding` ; lint, build et rendu principal validés.
- 2026-10-17 Alex : correctif renforcé Pi Browser — les routes de vote et de discussion acceptent désormais soit le JWT Atlasphere, soit directement le jeton Pi Mainnet vérifié côté serveur ; création/mise à jour automatique du profil Pi et repli frontend sur le jeton Pi si `/pi-auth/exchange` échoue. Test isolé `jeton Pi direct → vote + commentaire` réussi avec nettoyage ; py_compile, lint et build validés.
- 2026-10-17 Alex : authentification Pi Browser finalisée pour votes et commentaires — échange du jeton Pi Mainnet contre un JWT Atlasphere avant chaque action protégée, sujet JWT aligné sur `pi_profiles.user_id`, identité Pi autoritaire côté serveur et SDK configuré en Mainnet ; test isolé complet `Pi token → JWT → vote → commentaire` réussi avec nettoyage, py_compile, lint, build et routes OpenAPI validés, sans modification du flux de paiement.
- 2026-10-17 Alex : 3 jalons structurés ajoutés à chacun des 5 projets avec statuts `completed`, `in_progress`, `upcoming`, synchronisés en base et affichés avec badges multilingues ; vote réparé via API Atoms authentifiée, identité Pi résolue côté serveur, verrou transactionnel, doublon refusé et compteurs mis à jour immédiatement ; py_compile, lint, build, persistance et route OpenAPI validés. Le contrôle visuel automatisé est resté bloqué sur l’accueil après ses deux tentatives.
- 2026-10-17 Alex : budgets des 5 projets ramenés dans la plage demandée de 500 à 15 000 Pi — projets 1 à 5 : 12 000, 4 500, 15 000, 6 000 et 9 500 Pi ; source JSON et base active synchronisées, JSON validé.
- 2026-10-17 Alex : titres et descriptions des 5 projets localisés dynamiquement dans les 10 langues sur l’accueil, la liste et le détail ; discussion repassée en API même origine, lecture publique et interactions authentifiées rétablies, mutations sécurisées par propriété ; py_compile, lint, build et rendu principal validés.
- 2026-10-17 Alex : audit i18n général terminé et livré dans `I18N_AUDIT.md` — 10 langues et 49 routes analysées ; dictionnaires modulaires/russe/contenu reconnectés, statuts et catégories rendus multilingues, défauts par page priorisés ; lint, build et rendu principal validés.
- 2026-10-17 Alex : audit i18n général démarré — inventaire des routes, pages, composants, dictionnaires et contenus backend en cours ; validation séparée à venir.
- 2026-10-17 Alex : table `projects` remplacée atomiquement en base de développement par les 5 projets Atlasphere fournis (IDs 1–5), avec `created_at`/`updated_at` UTC renseignés et catégorie `technology` conservée ; source de redéploiement alignée et chargeur d’horodatage sécurisé. L’endpoint public reste sur l’ancien déploiement jusqu’à publication.
- 2026-10-17 Alex : source historique des 10 projets restaurée dans `mock_data/projects.json` (Pi Academy, PiHealth, GreenPi, PiCommerce SDK, PiMesh, PiKids, PiRemit, PiCredit, PiVault, PiGrid) ; JSON, unicité et syntaxe backend validés, remplacement exact prévu au prochain déploiement.
- 2026-10-17 Alex : affichage des projets fiabilisé dans l’App Viewer — appels API sur l’origine courante avec fallback vers l’endpoint public Atlasphere (5 projets confirmés) ; lint et build validés.
- 2026-10-17 Alex : projets restaurés sur l’accueil avec priorité aux statuts `voting`/`funding` et fallback sur les trois premiers projets ; tous les bandeaux et états de debug retirés, lint et build validés.
- 2026-10-14 Alex : 17 visuels marketing corrigés avec le logo officiel fourni par l’utilisateur, archive vérifiée et prête au téléchargement.
- 2026-10-14 Alex : feuille de route marketing Atlasphere complète livrée avec campagnes, briefs créatifs, storyboard, publications et KPIs.
- 2026-10-14 Alex : lien « 🏠 Accueil » retiré de la barre linguistique des 20 pages juridiques ; lint et build OK.
- 2026-10-14 Alex : barre de navigation juridique harmonisée sur 20 pages avec accueil, dix langues et drapeaux ; rendu statique vérifié, lint et build OK.
- 2026-10-13 Alex : wallet Atlasphere enregistré dans la configuration Pi ; pages juridiques basculées vers les fichiers HTML publics demandés.
- 2026-10-13 Alex : clé publique `validation-key.txt` remplacée par la valeur demandée ; lint et build frontend validés.
- 2026-10-13 Alex : démarrage backend réparé — commande Uvicorn et chemins Python alignés, routeurs Pi de nouveau chargés, validations shell/Python/OpenAPI réussies.
- 2026-10-13 Alex : mur de témoignages Pioneers livré sur `/feedback` — identité Pi vérifiée côté serveur, badge de paiement calculé depuis le registre, statistiques publiques, formulaire multilingue et accès navigation ; py_compile + lint + build OK.
- 2026-08-30 Alex : paiement Pi U2A réel durci — vérification autoritaire Pi Platform, idempotence par verrou transactionnel, complétion conditionnée à une approbation locale cohérente, contrôle d'identité payeur/compte, registre en lecture seule authentifiée, page `/payment-test` ; py_compile + lint + build OK.
- 2026-08-30 Alex : 10 visuels store régénérés sans texte IA, puis composition du vrai logo Atlasphere (colonne + π + globe + laurier) à côté du mot « Atlasphere » ; script reproductible `scripts/build_store_assets.py` ; sections INTRO 400×400 et PREVIEW 750×1500 affichées dans la page de téléchargement ; lint + build OK.
- 2026-08-29 Alex : 7 langues actives (EN/AR/ZH/RU/FR/PT/ES), ordre d'affichage conforme à la demande.
- 2026-08-29 Alex : store des propositions entièrement basé sur clés i18n + 4 projets inédits ajoutés (10 au total).
- 2026-08-29 Alex : 10 projets insérés en base ; la couche API traduit titres, descriptions, jalons, statuts et catégories.
- 2026-08-29 Alex : menu refondu (mega-menus filtrables, sections mobiles repliables, aria-expanded, fermeture via Échap).