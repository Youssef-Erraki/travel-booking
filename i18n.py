"""Travel Booking : traduction de l'interface (français, anglais, arabe, espagnol).

Les gabarits Jinja restent écrits en français. Quand le visiteur choisit une autre langue,
la réponse HTML passe par translate_html() juste avant l'envoi (app.after_request) :
chaque texte affiché entre deux balises, ainsi que les attributs placeholder / title / aria-label,
est cherché dans le dictionnaire T, puis dans les modèles PATTERNS (textes qui contiennent un nombre,
un prix ou une date). Le JavaScript reçoit les quelques phrases qu'il affiche lui-même (JS_KEYS).
Les contenus saisis par les utilisateurs (commentaires, avis, noms d'hôtels) ne sont pas traduits.
"""
import html as _html
import re
from functools import lru_cache

LANGS = {
    "fr": {"label": "Français", "flag": "fr", "dir": "ltr", "locale": "fr-FR"},
    "en": {"label": "English (UK)", "flag": "gb", "dir": "ltr", "locale": "en-GB"},
    "ar": {"label": "العربية", "flag": "ma", "dir": "rtl", "locale": "ar-MA"},
    "es": {"label": "Español", "flag": "es", "dir": "ltr", "locale": "es-ES"},
}
DEFAULT = "fr"

# français | anglais | arabe | espagnol
_RAW = """
Accueil | Home | الرئيسية | Inicio
Hôtels | Hotels | الفنادق | Hoteles
Vols | Flights | الرحلات | Vuelos
Carte | Map | الخريطة | Mapa
Administration | Administration | الإدارة | Administración
Mes réservations | My bookings | حجوزاتي | Mis reservas
Notifications | Notifications | الإشعارات | Notificaciones
Tout marquer comme lu | Mark all as read | تحديد الكل كمقروء | Marcar todo como leído
Chargement… | Loading… | جارٍ التحميل… | Cargando…
Voir toutes les notifications | See all notifications | عرض كل الإشعارات | Ver todas las notificaciones
Déconnexion | Sign out | تسجيل الخروج | Cerrar sesión
Connexion | Sign in | تسجيل الدخول | Iniciar sesión
Inscription | Register | إنشاء حساب | Registrarse
Devise | Currency | العملة | Moneda
Langue | Language | اللغة | Idioma
Choisissez votre langue | Select your language | اختر لغتك | Selecciona tu idioma
Suggéré pour vous | Suggested for you | مقترح لك | Sugerido para ti
Toutes les langues | All languages | كل اللغات | Todos los idiomas
Fermer | Close | إغلاق | Cerrar
Bonne année | Happy New Year | سنة سعيدة | Feliz Año Nuevo
min | min | د | min
j | d | ي | d
h | h | س | h
s | s | ث | s
Dirham marocain | Moroccan dirham | الدرهم المغربي | Dírham marroquí
Euro | Euro | اليورو | Euro
Dollar américain | US dollar | الدولار الأمريكي | Dólar estadounidense
🎆 Feu d'artifice | 🎆 Fireworks | 🎆 ألعاب نارية | 🎆 Fuegos artificiales
🎆 Thème Nouvel An 2027 · | 🎆 New Year 2027 theme · | 🎆 مظهر رأس السنة 2027 · | 🎆 Tema Año Nuevo 2027 ·
désactiver | turn off | إيقاف | desactivar
🎆 Activer le thème Nouvel An 2027 | 🎆 Turn on the New Year 2027 theme | 🎆 تفعيل مظهر رأس السنة 2027 | 🎆 Activar el tema Año Nuevo 2027
✨ Nouvelle année 2027 · vos prochains voyages commencent ici | ✨ New year 2027 · your next trips start here | ✨ سنة 2027 الجديدة · رحلاتك القادمة تبدأ هنا | ✨ Año nuevo 2027 · tus próximos viajes empiezan aquí
Plus que quelques jours avant <b>2027</b> ! | Only a few days left until <b>2027</b>! | بضعة أيام فقط قبل <b>2027</b>! | ¡Solo quedan unos días para <b>2027</b>!
🎉 Bonne année <b>2027</b> ! Toute l'équipe Travel Booking vous souhaite de beaux voyages. | 🎉 Happy New Year <b>2027</b>! The whole Travel Booking team wishes you wonderful trips. | 🎉 سنة <b>2027</b> سعيدة! فريق Travel Booking يتمنى لكم رحلات جميلة. | 🎉 ¡Feliz <b>2027</b>! Todo el equipo de Travel Booking te desea muy buenos viajes.
Rechercher. | Search. | ابحث. | Busca.
Réserver. | Book. | احجز. | Reserva.
Voyager | Travel | سافر | Viaja
Hôtels et vols au même endroit, des séjours choisis parmi des milliers d'avis. | Hotels and flights in one place, stays chosen from thousands of reviews. | الفنادق والرحلات في مكان واحد، وإقامات مختارة من بين آلاف التقييمات. | Hoteles y vuelos en un solo lugar, estancias elegidas entre miles de opiniones.
Coup de cœur | Our favourite | اختيارنا المفضل | Nuestro favorito
par nuit | per night | لليلة | por noche
Destinations populaires | Popular destinations | وجهات شائعة | Destinos populares
Destinations tendance | Trending destinations | وجهات رائجة | Destinos en tendencia
Les choix les plus populaires des voyageurs sur Travel Booking | Most popular choices for travellers on Travel Booking | الخيارات الأكثر شعبية لدى المسافرين على Travel Booking | Las opciones más populares de los viajeros en Travel Booking
🔥 Tendance | 🔥 Trending | 🔥 رائج | 🔥 Tendencia
Nos hôtels les mieux notés | Our top-rated hotels | فنادقنا الأعلى تقييماً | Nuestros hoteles mejor valorados
Comment ça marche ? | How does it work? | كيف يعمل؟ | ¿Cómo funciona?
Ville (ex : Paris) | City (e.g. Paris) | المدينة (مثال: Paris) | Ciudad (p. ej. Paris)
Prix max / nuit | Max price / night | أقصى سعر / ليلة | Precio máx. / noche
Rechercher | Search | البحث | Buscar
Sélectionner | Select | الاختيار | Seleccionar
Réserver | Book | الحجز | Reservar
Payer | Pay | الدفع | Pagar
Confirmer | Confirm | التأكيد | Confirmar
dès | from | ابتداءً من | desde
/ nuit | / night | / ليلة | / noche
Complet | Full | ممتلئ | Completo
Voir et réserver | See and book | عرض وحجز | Ver y reservar
EMSI 2026–2027 · Travel Booking | EMSI 2026–2027 · Travel Booking | EMSI 2026–2027 · Travel Booking | EMSI 2026–2027 · Travel Booking
Réservation confirmée | Booking confirmed | تم تأكيد الحجز | Reserva confirmada
Votre réservation | Your booking | حجزك | Tu reserva
pour | for | لـ | para
est confirmée. | is confirmed. | مؤكد. | está confirmada.
📄 Télécharger ma facture (PDF) | 📄 Download my invoice (PDF) | 📄 تحميل فاتورتي (PDF) | 📄 Descargar mi factura (PDF)
Voir mes réservations | See my bookings | عرض حجوزاتي | Ver mis reservas
Retour à l'accueil | Back to home | العودة إلى الرئيسية | Volver al inicio
← Retour aux vols | ← Back to flights | → العودة إلى الرحلات | ← Volver a los vuelos
← Retour aux hôtels | ← Back to hotels | → العودة إلى الفنادق | ← Volver a los hoteles
← Mes réservations | ← My bookings | → حجوزاتي | ← Mis reservas
Wikimedia Commons | Wikimedia Commons | ويكيميديا كومنز | Wikimedia Commons
places restantes | seats left | مقاعد متبقية | plazas libres
Nombre de passagers | Number of passengers | عدد المسافرين | Número de pasajeros
Estimation | Estimate | التقدير | Estimación
Continuer vers le paiement | Continue to payment | المتابعة إلى الدفع | Continuar al pago
Connectez-vous pour noter ce vol. | Sign in to rate this flight. | سجّل الدخول لتقييم هذه الرحلة. | Inicia sesión para valorar este vuelo.
Connectez-vous pour noter cet hôtel. | Sign in to rate this hotel. | سجّل الدخول لتقييم هذا الفندق. | Inicia sesión para valorar este hotel.
Connectez-vous pour écrire un commentaire. | Sign in to write a comment. | سجّل الدخول لكتابة تعليق. | Inicia sesión para escribir un comentario.
Se connecter | Sign in | تسجيل الدخول | Iniciar sesión
Ma note | My rating | تقييمي | Mi valoración
(une seule note par vol : vous pouvez la modifier) | (one rating per flight: you can change it) | (تقييم واحد لكل رحلة: يمكنك تعديله) | (una valoración por vuelo: puedes cambiarla)
(une seule note par hôtel : vous pouvez la modifier) | (one rating per hotel: you can change it) | (تقييم واحد لكل فندق: يمكنك تعديله) | (una valoración por hotel: puedes cambiarla)
Noter ce vol | Rate this flight | قيّم هذه الرحلة | Valorar este vuelo
Noter cet hôtel | Rate this hotel | قيّم هذا الفندق | Valorar este hotel
(une seule note par client) | (one rating per customer) | (تقييم واحد لكل زبون) | (una valoración por cliente)
Supprimer ma note | Delete my rating | حذف تقييمي | Eliminar mi valoración
Modifier ma note | Edit my rating | تعديل تقييمي | Editar mi valoración
Publier ma note | Post my rating | نشر تقييمي | Publicar mi valoración
Note du vol | Flight rating | تقييم الرحلة | Valoración del vuelo
Écrire un commentaire | Write a comment | اكتب تعليقاً | Escribir un comentario
(autant que vous voulez) | (as many as you like) | (بقدر ما تريد) | (tantos como quieras)
Publier le commentaire | Post comment | نشر التعليق | Publicar comentario
Vous | You | أنت | Tú
Supprimer | Delete | حذف | Eliminar
(admin) | (admin) | (مسؤول) | (admin)
Aucun commentaire pour l'instant. | No comments yet. | لا توجد تعليقات بعد. | Aún no hay comentarios.
Note de 1 à 5 étoiles | Rating from 1 to 5 stars | تقييم من 1 إلى 5 نجوم | Valoración de 1 a 5 estrellas
Une question, une remarque, un conseil… | A question, a remark, a tip… | سؤال، ملاحظة، نصيحة… | Una pregunta, un comentario, un consejo…
Rechercher un vol | Search for a flight | البحث عن رحلة | Buscar un vuelo
Rechercher un hôtel | Search for a hotel | البحث عن فندق | Buscar un hotel
Départ | Departure | المغادرة | Salida
Arrivée | Arrival | الوصول | Llegada
Prix max (MAD) | Max price (MAD) | أقصى سعر (درهم) | Precio máx. (MAD)
Places dispo. | Seats avail. | مقاعد متاحة | Plazas disp.
escale(s) | stop(s) | توقف | escala(s)
· direct | · direct | · مباشرة | · directo
Aucun vol ne correspond. | No flights match. | لا توجد رحلة مطابقة. | Ningún vuelo coincide.
Prestation | Service | الخدمة | Servicio
Détails | Details | التفاصيل | Detalles
Montant | Amount | المبلغ | Importe
Statut | Status | الحالة | Estado
📄 Facture | 📄 Invoice | 📄 الفاتورة | 📄 Factura
Annuler | Cancel | إلغاء | Cancelar
Aucune réservation pour le moment. | No bookings yet. | لا توجد حجوزات حالياً. | Aún no hay reservas.
En attente | Pending | في الانتظار | Pendiente
Confirmée | Confirmed | مؤكدة | Confirmada
Annulée | Cancelled | ملغاة | Cancelada
Note | Rating | التقييم | Valoración
👍 Points positifs | 👍 Positives | 👍 الإيجابيات | 👍 Puntos positivos
(facultatif) | (optional) | (اختياري) | (opcional)
👎 Points négatifs | 👎 Negatives | 👎 السلبيات | 👎 Puntos negativos
📷 Photo réelle : | 📷 Real photo: | 📷 صورة حقيقية: | 📷 Foto real:
Localisation | Location | الموقع | Ubicación
Ouvrir dans Google Maps | Open in Google Maps | فتح في خرائط Google | Abrir en Google Maps
Itinéraire jusqu'à l'hôtel | Directions to the hotel | الطريق إلى الفندق | Cómo llegar al hotel
À proximité (moins de 3 km) | Nearby (less than 3 km) | بالقرب (أقل من 3 كم) | Cerca (menos de 3 km)
Chambres | Rooms | الغرف | Habitaciones
Type | Type | النوع | Tipo
Prix / nuit | Price / night | السعر / ليلة | Precio / noche
Disponibilité | Availability | التوفر | Disponibilidad
Client | Customer | زبون | Cliente
Supprimer (admin) | Delete (admin) | حذف (مسؤول) | Eliminar (admin)
Chambre | Room | الغرفة | Habitación
Nombre de chambres | Number of rooms | عدد الغرف | Número de habitaciones
Le montant final est recalculé par le serveur. | The final amount is recalculated by the server. | يُعاد حساب المبلغ النهائي من طرف الخادم. | El importe final lo recalcula el servidor.
Carte de l'hôtel | Hotel map | خريطة الفندق | Mapa del hotel
Simple | Single | فردية | Individual
Connectez-vous pour envoyer une demande aux développeurs. | Sign in to send a request to the developers. | سجّل الدخول لإرسال طلب إلى المطورين. | Inicia sesión para enviar una solicitud a los desarrolladores.
Email de votre compte : la réponse vous sera envoyée ici. | Your account email: the reply will be sent here. | البريد الإلكتروني لحسابك: سيصلك الرد هنا. | Correo de tu cuenta: la respuesta se enviará aquí.
🔒 Connecté en tant que | 🔒 Signed in as | 🔒 متصل باسم | 🔒 Conectado como
Prenez soin de vos cheveux, même en voyage. | Take care of your hair, even when travelling. | اعتنِ بشعرك حتى أثناء السفر. | Cuida tu cabello, incluso de viaje.
SOINS CAPILLAIRES | HAIR CARE | العناية بالشعر | CUIDADO CAPILAR
Partenaire officiel de Travel Booking : bon voyage avec nous ! | Official partner of Travel Booking: have a great trip with us! | الشريك الرسمي لـ Travel Booking: رحلة سعيدة معنا! | Socio oficial de Travel Booking: ¡buen viaje con nosotros!
Découvrir → | Discover → | اكتشف ← | Descubrir →
Tout pour réussir vos soirées et enterrements de vie de garçon ou de jeune fille. | Everything for great parties and stag or hen nights. | كل ما تحتاجه لحفلات ناجحة. | Todo para triunfar en tus fiestas y despedidas de soltero o soltera.
Une pause gourmande avant le départ ou au retour de voyage. | A tasty break before you leave or when you get back. | استراحة شهية قبل السفر أو عند العودة. | Una pausa sabrosa antes de salir o al volver del viaje.
Voyagez l'esprit tranquille : votre santé entre de bonnes mains. | Travel with peace of mind: your health is in good hands. | سافر وبالك مرتاح: صحتك في أيدٍ أمينة. | Viaja tranquilo: tu salud está en buenas manos.
Prendre contact → | Get in touch → | تواصل معنا ← | Contactar →
DOCTEUR | DOCTOR | الطبيب | DOCTOR
✨ Annonce · Sponsor officiel | ✨ Ad · Official sponsor | ✨ إعلان · الراعي الرسمي | ✨ Anuncio · Patrocinador oficial
✨ Annonce | ✨ Ad | ✨ إعلان | ✨ Anuncio
Annonce | Advertisement | إعلان | Anuncio
Réduire l'annonce | Minimise the ad | تصغير الإعلان | Minimizar el anuncio
Partez l'esprit libre : votre voiture vous attend à l'arrivée. | Travel with peace of mind: your car is waiting when you arrive. | سافر وبالك مرتاح: سيارتك في انتظارك عند الوصول. | Viaja tranquilo: tu coche te espera a la llegada.
Achetez ou louez le bien qui vous ressemble, en toute confiance. | Buy or rent the home that suits you, with complete confidence. | اشترِ أو استأجر العقار الذي يناسبك بكل ثقة. | Compra o alquila la vivienda que te encaja, con total confianza.
Découvrir l'offre → | See the offer → | اكتشف العرض ← | Ver la oferta →
⭐ Sponsor officiel | ⭐ Official sponsor | ⭐ الراعي الرسمي | ⭐ Patrocinador oficial
Nos sponsors | Our sponsors | رعاتنا | Nuestros patrocinadores
Votre marque devant des milliers de voyageurs qui préparent leur séjour | Your brand in front of thousands of travellers planning their stay | علامتك التجارية أمام آلاف المسافرين الذين يحضّرون إقامتهم | Tu marca ante miles de viajeros que preparan su estancia
Emplacements sponsors | Sponsor spots | أماكن الرعاة | Espacios para patrocinadores
Votre logo ici | Your logo here | شعارك هنا | Tu logo aquí
Compagnie aérienne | Airline | شركة طيران | Aerolínea
Chaîne d'hôtels | Hotel chain | سلسلة فنادق | Cadena hotelera
Agence de voyage | Travel agency | وكالة أسفار | Agencia de viajes
Location de voitures | Car rental | كراء السيارات | Alquiler de coches
Assurance voyage | Travel insurance | تأمين السفر | Seguro de viaje
Opérateur mobile | Mobile operator | مشغل الهاتف | Operador móvil
Banque | Bank | بنك | Banco
Restaurant | Restaurant | مطعم | Restaurante
⭐ Meilleure visibilité | ⭐ Best visibility | ⭐ أفضل ظهور | ⭐ Máxima visibilidad
Tarif sur devis | Price on quotation | السعر حسب العرض | Precio según presupuesto
Logo dans le bandeau des sponsors | Logo in the sponsors banner | الشعار في شريط الرعاة | Logo en la banda de patrocinadores
Lien vers votre site | Link to your website | رابط نحو موقعك | Enlace a tu web
Offre mise en avant dans les notifications | Offer featured in notifications | عرض بارز في الإشعارات | Oferta destacada en las notificaciones
Carte dédiée sur la page d'accueil | Dedicated card on the home page | بطاقة خاصة في الصفحة الرئيسية | Tarjeta propia en la página de inicio
Devenir sponsor | Become a sponsor | كن راعياً | Hazte patrocinador
💼 Développeurs | 💼 Developers | 💼 المطورون | 💼 Desarrolladores
Vous voulez un site comme celui-ci ? | Want a website like this one? | تريد موقعاً مثل هذا؟ | ¿Quieres una web como esta?
Consultez | Contact | تواصل مع | Consulta a
: réservation en ligne, paiement, factures PDF, cartes, multilingue, base de données NoSQL… adaptés à votre activité. | : online booking, payment, PDF invoices, maps, multilingual, NoSQL database… tailored to your business. | : حجز عبر الإنترنت، دفع، فواتير PDF، خرائط، تعدد اللغات، قاعدة بيانات NoSQL… حسب نشاطك. | : reservas en línea, pago, facturas PDF, mapas, multilingüe, base de datos NoSQL… adaptado a tu negocio.
Demander un devis | Request a quote | اطلب عرض سعر | Pedir presupuesto
💼 Un site comme celui-ci ? Consultez les développeurs | 💼 A website like this one? Contact the developers | 💼 موقع مثل هذا؟ تواصل مع المطورين | 💼 ¿Una web como esta? Consulta a los desarrolladores
Contacter les développeurs | Contact the developers | التواصل مع المطورين | Contactar con los desarrolladores
Youssef Erraki & Abderhman Frikicha · sponsoring ou création d'un site comme Travel Booking | Youssef Erraki & Abderhman Frikicha · sponsorship or a website like Travel Booking | Youssef Erraki & Abderhman Frikicha · رعاية أو إنشاء موقع مثل Travel Booking | Youssef Erraki & Abderhman Frikicha · patrocinio o creación de una web como Travel Booking
Un site comme celui-ci | A website like this one | موقع مثل هذا | Una web como esta
Autre demande | Other request | طلب آخر | Otra solicitud
📣 Devenir sponsor | 📣 Become a sponsor | 📣 كن راعياً | 📣 Hazte patrocinador
💻 Un site comme celui-ci | 💻 A website like this one | 💻 موقع مثل هذا | 💻 Una web como esta
✉️ Autre demande | ✉️ Other request | ✉️ طلب آخر | ✉️ Otra solicitud
Formule de sponsoring | Sponsorship package | باقة الرعاية | Fórmula de patrocinio
Bronze | Bronze | برونزية | Bronce
Argent | Silver | فضية | Plata
Or | Gold | ذهبية | Oro
Votre nom | Your name | اسمك | Tu nombre
Entreprise (facultatif) | Company (optional) | الشركة (اختياري) | Empresa (opcional)
Téléphone (facultatif) | Phone (optional) | الهاتف (اختياري) | Teléfono (opcional)
Nom de l'entreprise | Company name | اسم الشركة | Nombre de la empresa
Votre projet | Your project | مشروعك | Tu proyecto
Décrivez votre besoin… | Describe what you need… | صف حاجتك… | Describe lo que necesitas…
Envoyer la demande | Send the request | إرسال الطلب | Enviar la solicitud
Indiquez votre nom (2 à 60 caractères). | Enter your name (2 to 60 characters). | أدخل اسمك (من 2 إلى 60 حرفاً). | Indica tu nombre (de 2 a 60 caracteres).
Nom d'entreprise trop long. | Company name too long. | اسم الشركة طويل جداً. | Nombre de empresa demasiado largo.
Choisissez le type de demande. | Choose the type of request. | اختر نوع الطلب. | Elige el tipo de solicitud.
Choisissez une formule de sponsoring. | Choose a sponsorship package. | اختر باقة رعاية. | Elige una fórmula de patrocinio.
Le message doit contenir 10 à 1500 caractères. | The message must contain 10 to 1500 characters. | يجب أن تحتوي الرسالة على 10 إلى 1500 حرف. | El mensaje debe tener de 10 a 1500 caracteres.
Demande refusée. | Request refused. | تم رفض الطلب. | Solicitud rechazada.
Vérifiez les champs signalés en rouge. | Check the fields marked in red. | تحقق من الحقول المشار إليها بالأحمر. | Revisa los campos marcados en rojo.
Merci ! Votre demande a été envoyée à Youssef Erraki & Abderhman Frikicha, nous vous répondrons rapidement. | Thank you! Your request has been sent to Youssef Erraki & Abderhman Frikicha, we will reply soon. | شكراً! تم إرسال طلبك إلى Youssef Erraki و Abderhman Frikicha، وسنرد عليك قريباً. | ¡Gracias! Tu solicitud se ha enviado a Youssef Erraki & Abderhman Frikicha, te responderemos pronto.
Devenir sponsor · | Become a sponsor · | كن راعياً · | Hazte patrocinador ·
Carte (simulée) | Card (simulated) | بطاقة (محاكاة) | Tarjeta (simulada)
Réservation | Booking | حجز | Reserva
Annulation | Cancellation | إلغاء | Cancelación
Commentaire | Comment | تعليق | Comentario
Bienvenue | Welcome | مرحباً | Bienvenida
Economy | Economy | الاقتصادية | Turista
Business | Business | رجال الأعمال | Business
Double | Double | مزدوجة | Doble
Suite | Suite | جناح | Suite
Wi-Fi | Wi-Fi | واي فاي | Wi-Fi
Petit-déjeuner | Breakfast | فطور الصباح | Desayuno
Climatisation | Air conditioning | تكييف | Aire acondicionado
Terrasse | Terrace | شرفة | Terraza
Ville ou nom | City or name | المدينة أو الاسم | Ciudad o nombre
Étoiles min. | Min. stars | أقل عدد نجوم | Estrellas mín.
Toutes | All | الكل | Todas
★ et + | ★ and up | ★ فأكثر | ★ o más
Trier par | Sort by | ترتيب حسب | Ordenar por
Pertinence | Relevance | الأهمية | Relevancia
Prix croissant | Price: low to high | السعر: من الأقل إلى الأعلى | Precio ascendente
Prix décroissant | Price: high to low | السعر: من الأعلى إلى الأقل | Precio descendente
Étoiles | Stars | النجوم | Estrellas
Disponibles | Available | المتاحة | Disponibles
📍 Près de moi | 📍 Near me | 📍 بالقرب مني | 📍 Cerca de mí
Annuler le tri par distance | Cancel distance sorting | إلغاء الترتيب حسب المسافة | Quitar el orden por distancia
🗺️ Voir sur la carte | 🗺️ See on the map | 🗺️ عرض على الخريطة | 🗺️ Ver en el mapa
Aucun hôtel ne correspond à votre recherche. | No hotels match your search. | لا يوجد فندق يطابق بحثك. | Ningún hotel coincide con tu búsqueda.
« Précédent | « Previous | » السابق | « Anterior
Suivant » | Next » | التالي « | Siguiente »
Pagination | Pagination | ترقيم الصفحات | Paginación
Carte des hôtels | Hotel map | خريطة الفنادق | Mapa de hoteles
Afficher | Show | عرض | Mostrar
📍 Ma position | 📍 My location | 📍 موقعي | 📍 Mi ubicación
Paris, London, Barcelona… | Paris, London, Barcelona… | Paris, London, Barcelona… | Paris, London, Barcelona…
⬇ Télécharger en PDF | ⬇ Download as PDF | ⬇ تحميل بصيغة PDF | ⬇ Descargar en PDF
🖨 Imprimer | 🖨 Print | 🖨 طباعة | 🖨 Imprimir
Préparation du PDF… | Preparing the PDF… | جارٍ تحضير ملف PDF… | Preparando el PDF…
ANNULÉE | CANCELLED | ملغاة | CANCELADA
Plateforme de réservation d'hôtels et de vols | Hotel and flight booking platform | منصة لحجز الفنادق والرحلات | Plataforma de reserva de hoteles y vuelos
Projet EMSI Rabat · 2026-2027 | EMSI Rabat project · 2026-2027 | مشروع EMSI الرباط · 2026-2027 | Proyecto EMSI Rabat · 2026-2027
FACTURE | INVOICE | فاتورة | FACTURA
Facturé à | Billed to | الفاتورة باسم | Facturado a
Paiement | Payment | الدفع | Pago
Payé | Paid | مدفوعة | Pagado
Aucun paiement accepté | No payment accepted | لم يُقبل أي دفع | Ningún pago aceptado
Description | Description | الوصف | Descripción
Quantité | Quantity | الكمية | Cantidad
Prix unitaire | Unit price | سعر الوحدة | Precio unitario
Nuits | Nights | الليالي | Noches
Total HT | Total excl. tax | المجموع بدون ضريبة | Total sin impuestos
TVA | VAT | الضريبة على القيمة المضافة | IVA
non applicable (projet) | not applicable (project) | غير مطبقة (مشروع) | no aplicable (proyecto)
Total payé | Total paid | المجموع المدفوع | Total pagado
Équivalent indicatif | Indicative equivalent | المعادل التقريبي | Equivalente orientativo
Billet électronique | E-ticket | تذكرة إلكترونية | Billete electrónico
Document généré par l'application Travel Booking (projet pédagogique). Le paiement est simulé : aucune somme n'a été réellement débitée. Montants exprimés en dirhams marocains (MAD). | Document generated by the Travel Booking application (student project). The payment is simulated: no money was actually charged. Amounts in Moroccan dirhams (MAD). | وثيقة صادرة عن تطبيق Travel Booking (مشروع تعليمي). الدفع محاكاة: لم يُقتطع أي مبلغ فعلياً. المبالغ بالدرهم المغربي (MAD). | Documento generado por la aplicación Travel Booking (proyecto educativo). El pago es simulado: no se ha cobrado ningún importe. Importes en dírhams marroquíes (MAD).
QR code du billet | Ticket QR code | رمز QR للتذكرة | Código QR del billete
Email | Email | البريد الإلكتروني | Correo electrónico
Mot de passe | Password | كلمة المرور | Contraseña
Pas de compte ? | No account? | ليس لديك حساب؟ | ¿No tienes cuenta?
S'inscrire | Register | إنشاء حساب | Registrarse
Comptes de démo : | Demo accounts: | حسابات تجريبية: | Cuentas de demostración:
(voyageur) | (traveller) | (مسافر) | (viajero)
(gestionnaire) | (manager) | (مسير) | (gestor)
non lue | unread | غير مقروءة | no leída
Aucune notification pour l'instant. | No notifications yet. | لا توجد إشعارات حالياً. | Aún no hay notificaciones.
Récapitulatif | Summary | الملخص | Resumen
Paiement simulé | Simulated payment | دفع تجريبي | Pago simulado
🎲 Remplir au hasard (test) | 🎲 Random fill (test) | 🎲 ملء عشوائي (اختبار) | 🎲 Rellenar al azar (prueba)
🎲 Carte refusée (test) | 🎲 Declined card (test) | 🎲 بطاقة مرفوضة (اختبار) | 🎲 Tarjeta rechazada (prueba)
Aucun vrai paiement. Le numéro doit être valide (clé de Luhn), par exemple | No real payment. The number must be valid (Luhn check), for example | لا يوجد دفع حقيقي. يجب أن يكون الرقم صحيحاً (مفتاح Luhn)، مثلاً | Ningún pago real. El número debe ser válido (clave de Luhn), por ejemplo
. Un numéro valide finissant par | . A valid number ending in | . رقم صحيح ينتهي بـ | . Un número válido que termine en
simule un refus de la banque. Le numéro complet et le CVV ne sont jamais enregistrés. | simulates a bank refusal. The full number and the CVV are never stored. | يحاكي رفض البنك. لا يتم أبداً حفظ الرقم الكامل ولا رمز CVV. | simula un rechazo del banco. El número completo y el CVV nunca se guardan.
CARTE | CARD | بطاقة | TARJETA
Titulaire | Cardholder | صاحب البطاقة | Titular
NOM PRÉNOM | FULL NAME | الاسم الكامل | NOMBRE APELLIDO
Expire | Expires | تنتهي | Caduca
MM/AA | MM/YY | MM/YY | MM/AA
💳 Carte bancaire | 💳 Bank card | 💳 البطاقة البنكية | 💳 Tarjeta bancaria
🧾 Facturation | 🧾 Billing | 🧾 الفوترة | 🧾 Facturación
Pays | Country | البلد | País
J'accepte les conditions de vente (simulation pédagogique). | I accept the terms of sale (educational simulation). | أوافق على شروط البيع (محاكاة تعليمية). | Acepto las condiciones de venta (simulación educativa).
Nom du titulaire | Cardholder name | اسم صاحب البطاقة | Nombre del titular
Nom du titulaire (comme sur la carte) | Cardholder name (as on the card) | اسم صاحب البطاقة (كما في البطاقة) | Nombre del titular (como en la tarjeta)
Date d'expiration | Expiry date | تاريخ الانتهاء | Fecha de caducidad
nom@exemple.com | name@example.com | name@example.com | nombre@ejemplo.com
Numéro de carte | Card number | رقم البطاقة | Número de tarjeta
Expiration (MM/AA) | Expiry (MM/YY) | تاريخ الانتهاء (MM/YY) | Caducidad (MM/AA)
Téléphone | Phone | الهاتف | Teléfono
Adresse | Address | العنوان | Dirección
Ville | City | المدينة | Ciudad
Code postal | Postcode | الرمز البريدي | Código postal
Mon profil | My profile | ملفي الشخصي | Mi perfil
Nom : | Name: | الاسم: | Nombre:
Email : | Email: | البريد الإلكتروني: | Correo:
Rôle : | Role: | الدور: | Rol:
client | customer | زبون | cliente
admin | admin | مسؤول | admin
Créer un compte | Create an account | إنشاء حساب | Crear una cuenta
Nom complet | Full name | الاسم الكامل | Nombre completo
Mot de passe (6 caractères min.) | Password (6 characters min.) | كلمة المرور (6 أحرف على الأقل) | Contraseña (mín. 6 caracteres)
Déjà inscrit ? | Already registered? | لديك حساب؟ | ¿Ya tienes cuenta?
Séjour | Stay | الإقامة | Estancia
Date | Date | التاريخ | Fecha
Passagers | Passengers | المسافرون | Pasajeros
Vol | Flight | الرحلة | Vuelo
Hôtel | Hotel | الفندق | Hotel
Billet valide | Valid ticket | تذكرة صالحة | Billete válido
Page de vérification ouverte par le QR code de la facture. Lien signé : il ne permet de voir que cette réservation. | Verification page opened by the invoice QR code. Signed link: it only shows this booking. | صفحة تحقق تُفتح عبر رمز QR في الفاتورة. رابط موقّع: لا يعرض إلا هذا الحجز. | Página de verificación abierta por el código QR de la factura. Enlace firmado: solo muestra esta reserva.
France | France | فرنسا | Francia
Royaume-Uni | United Kingdom | المملكة المتحدة | Reino Unido
Espagne | Spain | إسبانيا | España
Italie | Italy | إيطاليا | Italia
Autriche | Austria | النمسا | Austria
Pays-Bas | Netherlands | هولندا | Países Bajos
Maroc | Morocco | المغرب | Marruecos
Belgique | Belgium | بلجيكا | Bélgica
Suisse | Switzerland | سويسرا | Suiza
Canada | Canada | كندا | Canadá
Allemagne | Germany | ألمانيا | Alemania
États-Unis | United States | الولايات المتحدة | Estados Unidos
Inde | India | الهند | India
Autre | Other | أخرى | Otro
Choisissez… | Choose… | اختر… | Elige…
Erreur | Error | خطأ | Error
Page introuvable | Page not found | الصفحة غير موجودة | Página no encontrada
Adresse email invalide. | Invalid email address. | عنوان البريد الإلكتروني غير صالح. | Dirección de correo no válida.
Adresse trop courte. | Address too short. | العنوان قصير جداً. | Dirección demasiado corta.
Aucune note à supprimer. | No rating to delete. | لا يوجد تقييم لحذفه. | No hay valoración que eliminar.
Avis introuvable. | Review not found. | التقييم غير موجود. | Opinión no encontrada.
Avis supprimé. | Review deleted. | تم حذف التقييم. | Opinión eliminada.
Cet email est déjà utilisé. | This email is already used. | هذا البريد الإلكتروني مستعمل من قبل. | Este correo ya está en uso.
Cette carte est expirée. | This card has expired. | انتهت صلاحية هذه البطاقة. | Esta tarjeta ha caducado.
Cette réservation ne peut pas être payée. | This booking cannot be paid. | لا يمكن دفع هذا الحجز. | Esta reserva no se puede pagar.
Chambre introuvable. | Room not found. | الغرفة غير موجودة. | Habitación no encontrada.
Choisissez un pays. | Choose a country. | اختر بلداً. | Elige un país.
Choisissez une note de 1 à 5 étoiles. | Choose a rating from 1 to 5 stars. | اختر تقييماً من 1 إلى 5 نجوم. | Elige una valoración de 1 a 5 estrellas.
Code postal invalide. | Invalid postcode. | الرمز البريدي غير صالح. | Código postal no válido.
Commentaire publié. | Comment posted. | تم نشر التعليق. | Comentario publicado.
Commentaire supprimé. | Comment deleted. | تم حذف التعليق. | Comentario eliminado.
Compte créé, connectez-vous. | Account created, please sign in. | تم إنشاء الحساب، سجّل الدخول. | Cuenta creada, inicia sesión.
Date d'expiration au format MM/AA. | Expiry date in MM/YY format. | تاريخ الانتهاء بصيغة MM/YY. | Fecha de caducidad en formato MM/AA.
Date d'expiration trop lointaine. | Expiry date too far ahead. | تاريخ الانتهاء بعيد جداً. | Fecha de caducidad demasiado lejana.
Dates invalides. | Invalid dates. | تواريخ غير صالحة. | Fechas no válidas.
Email ou mot de passe incorrect, ou compte désactivé. | Wrong email or password, or account disabled. | البريد الإلكتروني أو كلمة المرور غير صحيحة، أو الحساب معطل. | Correo o contraseña incorrectos, o cuenta desactivada.
Hôtel introuvable. | Hotel not found. | الفندق غير موجود. | Hotel no encontrado.
La facture est disponible après le paiement. | The invoice is available after payment. | الفاتورة متاحة بعد الدفع. | La factura está disponible tras el pago.
La note doit être comprise entre 1 et 5 étoiles. | The rating must be between 1 and 5 stars. | يجب أن يكون التقييم بين 1 و5 نجوم. | La valoración debe estar entre 1 y 5 estrellas.
La quantité doit être au moins 1. | The quantity must be at least 1. | يجب أن تكون الكمية 1 على الأقل. | La cantidad debe ser al menos 1.
Le commentaire est vide. | The comment is empty. | التعليق فارغ. | El comentario está vacío.
Le numéro de carte doit contenir 13 à 19 chiffres. | The card number must have 13 to 19 digits. | يجب أن يحتوي رقم البطاقة على 13 إلى 19 رقماً. | El número de tarjeta debe tener de 13 a 19 cifras.
Les dates sont incohérentes (arrivée future, départ après l'arrivée). | The dates are inconsistent (future arrival, departure after arrival). | التواريخ غير منسجمة (وصول مستقبلي، ومغادرة بعد الوصول). | Las fechas no son coherentes (llegada futura, salida después de la llegada).
Merci pour votre note. | Thank you for your rating. | شكراً على تقييمك. | Gracias por tu valoración.
Merci, votre avis a été publié. | Thank you, your review has been posted. | شكراً، تم نشر تقييمك. | Gracias, tu opinión se ha publicado.
Nom du titulaire invalide (lettres uniquement, 3 à 60 caractères). | Invalid cardholder name (letters only, 3 to 60 characters). | اسم صاحب البطاقة غير صالح (حروف فقط، من 3 إلى 60 حرفاً). | Nombre del titular no válido (solo letras, de 3 a 60 caracteres).
Note supprimée. | Rating deleted. | تم حذف التقييم. | Valoración eliminada.
Numéro de carte invalide (clé de contrôle de Luhn incorrecte). | Invalid card number (wrong Luhn check digit). | رقم البطاقة غير صالح (مفتاح Luhn غير صحيح). | Número de tarjeta no válido (dígito de control de Luhn incorrecto).
Paiement accepté, réservation confirmée. | Payment accepted, booking confirmed. | تم قبول الدفع وتأكيد الحجز. | Pago aceptado, reserva confirmada.
Paiement refusé ou stock épuisé. Réessayez. | Payment declined or sold out. Try again. | تم رفض الدفع أو نفد المخزون. حاول مرة أخرى. | Pago rechazado o agotado. Inténtalo de nuevo.
Pas assez de places sur ce vol. | Not enough seats on this flight. | لا توجد مقاعد كافية في هذه الرحلة. | No hay plazas suficientes en este vuelo.
Réservation annulée. | Booking cancelled. | تم إلغاء الحجز. | Reserva cancelada.
Réservation annulée (stock restitué une seule fois). | Booking cancelled (stock given back only once). | تم إلغاء الحجز (أُعيد المخزون مرة واحدة فقط). | Reserva cancelada (stock devuelto una sola vez).
Stock insuffisant pour cette chambre. | Not enough stock for this room. | المخزون غير كافٍ لهذه الغرفة. | Stock insuficiente para esta habitación.
Suppression impossible. | Cannot delete. | تعذر الحذف. | No se puede eliminar.
Téléphone invalide (8 à 15 chiffres). | Invalid phone number (8 to 15 digits). | رقم الهاتف غير صالح (من 8 إلى 15 رقماً). | Teléfono no válido (de 8 a 15 cifras).
Veuillez vous connecter. | Please sign in. | يرجى تسجيل الدخول. | Inicia sesión, por favor.
Ville manquante. | City missing. | المدينة مفقودة. | Falta la ciudad.
Vol introuvable. | Flight not found. | الرحلة غير موجودة. | Vuelo no encontrado.
Votre avis a été modifié. | Your review has been updated. | تم تعديل تقييمك. | Tu opinión se ha modificado.
Votre note a été modifiée. | Your rating has been updated. | تم تعديل تقييمك. | Tu valoración se ha modificado.
Vous avez déjà noté ce vol. | You have already rated this flight. | لقد قيّمت هذه الرحلة من قبل. | Ya has valorado este vuelo.
Vous avez déjà noté cet hôtel : modifiez votre note. | You have already rated this hotel: edit your rating. | لقد قيّمت هذا الفندق من قبل: عدّل تقييمك. | Ya has valorado este hotel: edita tu valoración.
Vérifiez les champs (mot de passe : 6 caractères minimum). | Check the fields (password: 6 characters minimum). | تحقق من الحقول (كلمة المرور: 6 أحرف على الأقل). | Revisa los campos (contraseña: mínimo 6 caracteres).
Vérifiez les champs signalés en rouge : aucun paiement n'a été tenté. | Check the fields marked in red: no payment was attempted. | تحقق من الحقول المشار إليها بالأحمر: لم تتم أي محاولة دفع. | Revisa los campos marcados en rojo: no se ha intentado ningún pago.
Élément introuvable. | Item not found. | العنصر غير موجود. | Elemento no encontrado.
Langue modifiée. | Language changed. | تم تغيير اللغة. | Idioma cambiado.
La localisation n'est pas disponible dans ce navigateur. | Location is not available in this browser. | تحديد الموقع غير متاح في هذا المتصفح. | La ubicación no está disponible en este navegador.
Position refusée ou indisponible : autorisez la localisation dans le navigateur. | Location refused or unavailable: allow location in the browser. | تم رفض الموقع أو غير متاح: اسمح بتحديد الموقع في المتصفح. | Ubicación rechazada o no disponible: permite la ubicación en el navegador.
Photo Unsplash | Unsplash photo | صورة من Unsplash | Foto de Unsplash
Coucher du soleil | Sunset | غروب الشمس | Atardecer
Journée | Daytime | النهار | Día
Crépuscule | Dusk | الغسق | Crepúsculo
Bungalow sur l'eau | Overwater bungalow | كوخ فوق الماء | Bungaló sobre el agua
Bungalows sur l'eau | Overwater bungalows | أكواخ فوق الماء | Bungalós sobre el agua
Soirée sur la plage | Evening on the beach | أمسية على الشاطئ | Noche en la playa
Resort en bord de mer | Seaside resort | منتجع على البحر | Resort junto al mar
Resort aux Maldives | Resort in the Maldives | منتجع في المالديف | Resort en Maldivas
Ponton vers l'hôtel | Jetty to the hotel | رصيف نحو الفندق | Pasarela hacia el hotel
Piscine face à la mer | Pool facing the sea | مسبح مطل على البحر | Piscina frente al mar
Nuit | Night | الليل | Noche
Matin | Morning | الصباح | Mañana
Lever du soleil | Sunrise | شروق الشمس | Amanecer
Hôtel en bord de mer | Seafront hotel | فندق على البحر | Hotel frente al mar
Hôtel au coucher du soleil | Hotel at sunset | فندق عند الغروب | Hotel al atardecer
Fin d'après-midi | Late afternoon | آخر المساء | Final de la tarde
Après-midi | Afternoon | بعد الظهر | Tarde
Aube | Dawn | الفجر | Alba
Feu d'artifice sur le port | Fireworks over the harbour | ألعاب نارية فوق الميناء | Fuegos artificiales sobre el puerto
Feu d'artifice sur la plage | Fireworks over the beach | ألعاب نارية فوق الشاطئ | Fuegos artificiales sobre la playa
Feu d'artifice sur la mer | Fireworks over the sea | ألعاب نارية فوق البحر | Fuegos artificiales sobre el mar
Feu d'artifice sur la baie | Fireworks over the bay | ألعاب نارية فوق الخليج | Fuegos artificiales sobre la bahía
Feu d'artifice sur l'eau | Fireworks over the water | ألعاب نارية فوق الماء | Fuegos artificiales sobre el agua
Feu d'artifice du Nouvel An | New Year fireworks | ألعاب نارية لرأس السنة | Fuegos artificiales de Año Nuevo
Feu d'artifice au bord de l'eau | Fireworks by the water | ألعاب نارية على ضفة الماء | Fuegos artificiales junto al agua
"""

T = {}
for _line in _RAW.strip().splitlines():
    _p = [x.strip() for x in _line.split(" | ")]
    if len(_p) == 4:
        T[_p[0]] = {"en": _p[1], "ar": _p[2], "es": _p[3]}

# Textes construits avec des valeurs (nombre, prix, ville, date). {0}, {1}… = groupes capturés,
# eux-mêmes traduits s'ils sont dans le dictionnaire (ex. « Double », « France »).
_PAT = [
    (r"Commentaires \((\d+)\)", "Comments ({0})", "التعليقات ({0})", "Comentarios ({0})"),
    (r"📍 à ([\d.]+) km", "📍 {0} km away", "📍 على بعد {0} كم", "📍 a {0} km"),
    (r"(\d+) chambres", "{0} rooms", "{0} غرف", "{0} habitaciones"),
    (r"(\d+) places restantes", "{0} seats left", "{0} مقاعد متبقية", "{0} plazas libres"),
    (r"(\d+) places", "{0} seats", "{0} مقاعد", "{0} plazas"),
    (r"(\d+) restantes", "{0} left", "{0} متبقية", "{0} libres"),
    (r"(\d+) passager\(s\)", "{0} passenger(s)", "{0} مسافر(ين)", "{0} pasajero(s)"),
    (r"(\d+) passager\(s\) · (.+)", "{0} passenger(s) · {1}", "{0} مسافر(ين) · {1}", "{0} pasajero(s) · {1}"),
    (r"(.+) / passager", "{0} / passenger", "{0} / مسافر", "{0} / pasajero"),
    (r"dès (.+)", "from {0}", "ابتداءً من {0}", "desde {0}"),
    (r"Note du vol \(([\d.]+)/5 · (\d+) notes?\)", "Flight rating ({0}/5 · {1} ratings)", "تقييم الرحلة ({0}/5 · {1} تقييمات)", "Valoración del vuelo ({0}/5 · {1} valoraciones)"),
    (r"(\d+) vol\(s\) trouvé\(s\)", "{0} flight(s) found", "تم العثور على {0} رحلة", "{0} vuelo(s) encontrado(s)"),
    (r"(\d+) vol\(s\) trouvé\(s\) · les (\d+) premiers par date sont affichés, affinez la recherche",
     "{0} flight(s) found · the first {1} by date are shown, refine your search",
     "تم العثور على {0} رحلة · تُعرض أول {1} حسب التاريخ، دقّق بحثك",
     "{0} vuelo(s) encontrado(s) · se muestran los {1} primeros por fecha, afina la búsqueda"),
    (r"(\d+) hôtel\(s\) trouvé\(s\)", "{0} hotel(s) found", "تم العثور على {0} فندق", "{0} hotel(es) encontrado(s)"),
    (r"(\d+) hôtel\(s\) trouvé\(s\) · triés du plus proche au plus loin de votre position",
     "{0} hotel(s) found · sorted from nearest to farthest from you",
     "تم العثور على {0} فندق · مرتبة من الأقرب إلى الأبعد عن موقعك",
     "{0} hotel(es) encontrado(s) · ordenados del más cercano al más lejano"),
    (r"(\d+) hôtel\(s\) affiché\(s\) · cliquez sur un point pour ouvrir la fiche",
     "{0} hotel(s) shown · click a point to open its page", "{0} فندق معروض · انقر على نقطة لفتح صفحته",
     "{0} hotel(es) mostrado(s) · haz clic en un punto para abrir la ficha"),
    (r"(\d+) hôtel\(s\) affiché\(s\) \(toutes les villes\) · cliquez sur un point pour ouvrir la fiche",
     "{0} hotel(s) shown (all cities) · click a point to open its page", "{0} فندق معروض (كل المدن) · انقر على نقطة لفتح صفحته",
     "{0} hotel(es) mostrado(s) (todas las ciudades) · haz clic en un punto para abrir la ficha"),
    (r"Hôtels de (.+) sur la carte", "{0} hotels on the map", "فنادق {0} على الخريطة", "Hoteles de {0} en el mapa"),
    (r"· (★*) · à ([\d.]+) km · dès (.+)", "· {0} · {1} km away · from {2}", "· {0} · على بعد {1} كم · ابتداءً من {2}", "· {0} · a {1} km · desde {2}"),
    (r"Notes et avis \((\d+) · moyenne ([\d.]+)/10\)", "Ratings and reviews ({0} · average {1}/10)", "التقييمات والآراء ({0} · المعدل {1}/10)", "Valoraciones y opiniones ({0} · media {1}/10)"),
    (r"· modifié le (.+)", "· edited on {0}", "· عُدّل في {0}", "· modificado el {0}"),
    (r"(Simple|Double|Suite) – (.+)", "{0} – {1}", "{0} – {1}", "{0} – {1}"),
    (r"(Simple|Double|Suite) × (\d+)", "{0} × {1}", "{0} × {1}", "{0} × {1}"),
    (r"Chambre (\S+) × (\d+) · du (\S+) au (\S+)", "{0} room × {1} · from {2} to {3}", "غرفة {0} × {1} · من {2} إلى {3}", "Habitación {0} × {1} · del {2} al {3}"),
    (r"Total : (.+)", "Total: {0}", "المجموع: {0}", "Total: {0}"),
    (r"Montant débité en dirhams : (.+) \(taux indicatif\)", "Amount charged in dirhams: {0} (indicative rate)", "المبلغ المقتطع بالدرهم: {0} (سعر تقريبي)", "Importe cobrado en dírhams: {0} (tipo orientativo)"),
    (r"🔒 Payer (.+)", "🔒 Pay {0}", "🔒 ادفع {0}", "🔒 Pagar {0}"),
    (r"(\d) · (Rechercher|Sélectionner|Réserver|Payer|Confirmer)", "{0} · {1}", "{0} · {1}", "{0} · {1}"),
    (r"Facture F(\d+) · Travel Booking", "Invoice F{0} · Travel Booking", "الفاتورة F{0} · Travel Booking", "Factura F{0} · Travel Booking"),
    (r"N° F(\d+) · réservation B(\d+)", "No. F{0} · booking B{1}", "رقم F{0} · الحجز B{1}", "N.º F{0} · reserva B{1}"),
    (r"Émise le (.+)", "Issued on {0}", "صدرت في {0}", "Emitida el {0}"),
    (r"Réservée le (.+)", "Booked on {0}", "حُجزت في {0}", "Reservada el {0}"),
    (r"Titulaire : (.+)", "Cardholder: {0}", "صاحب البطاقة: {0}", "Titular: {0}"),
    (r"le (\d{4}-\d\d-\d\d.*)", "on {0}", "في {0}", "el {0}"),
    (r"Hôtel · (.+) · chambre (.+)", "Hotel · {0} · {1} room", "فندق · {0} · غرفة {1}", "Hotel · {0} · habitación {1}"),
    (r"Séjour du (\S+) au (\S+)", "Stay from {0} to {1}", "إقامة من {0} إلى {1}", "Estancia del {0} al {1}"),
    (r"du (\S+) au (\S+)", "from {0} to {1}", "من {0} إلى {1}", "del {0} al {1}"),
    (r"Vol · (.+)", "Flight · {0}", "رحلة · {0}", "Vuelo · {0}"),
    (r"Scannez ce QR code pour vérifier la réservation n° B(\d+) : il ouvre une page qui indique si le billet est valide\.",
     "Scan this QR code to check booking no. B{0}: it opens a page showing whether the ticket is valid.",
     "امسح رمز QR هذا للتحقق من الحجز رقم B{0}: يفتح صفحة تبيّن إن كانت التذكرة صالحة.",
     "Escanea este código QR para comprobar la reserva n.º B{0}: abre una página que indica si el billete es válido."),
    (r"Billet n° B(\d+)", "Ticket no. B{0}", "التذكرة رقم B{0}", "Billete n.º B{0}"),
    (r"Hôtel (\d)★ à (.+)\. Note moyenne ([\d.]+)/10 sur (\d+) avis \(Booking\.com\)\.",
     "{0}★ hotel in {1}. Average rating {2}/10 from {3} reviews (Booking.com).",
     "فندق {0}★ في {1}. متوسط التقييم {2}/10 من {3} رأي (Booking.com).",
     "Hotel de {0}★ en {1}. Valoración media {2}/10 de {3} opiniones (Booking.com)."),
    (r"(\d+) hôtels à (.+)\.", "{0} hotels in {1}.", "{0} فندق في {1}.", "{0} hoteles en {1}."),
    (r"(\d+) hôtels", "{0} hotels", "{0} فندق", "{0} hoteles"),
    (r"(\d+) réservations? ce mois-ci", "{0} bookings this month", "{0} حجز هذا الشهر", "{0} reservas este mes"),
    (r"📷 Photo réelle d'un avion (.+?) : (.+)", "📷 Real photo of a {0} plane: {1}", "📷 صورة حقيقية لطائرة {0}: {1}", "📷 Foto real de un avión de {0}: {1}"),
    (r"(.+) · Photo Unsplash", "{0} · Unsplash photo", "{0} · صورة من Unsplash", "{0} · Foto de Unsplash"),
    (r"(\S+) · (Dirham marocain|Euro|Dollar américain)", "{0} · {1}", "{0} · {1}", "{0} · {1}"),
    (r"(.+) · (Economy|Business) · (\d+) escale\(s\)", "{0} · {1} · {2} stop(s)", "{0} · {1} · {2} توقف", "{0} · {1} · {2} escala(s)"),
    (r"(.+) · (Economy|Business) · direct", "{0} · {1} · direct", "{0} · {1} · مباشرة", "{0} · {1} · directo"),
    (r"(.+) a répondu sur (.+) : « (.*) »", "{0} replied on {1}: « {2} »", "ردّ {0} على {1}: « {2} »", "{0} respondió en {1}: « {2} »"),
    (r"Bienvenue (.+) ! Votre compte est créé\.", "Welcome {0}! Your account has been created.", "مرحباً {0}! تم إنشاء حسابك.", "¡Bienvenido/a, {0}! Tu cuenta está creada."),
    (r"Nouvel utilisateur inscrit : (.+)\.", "New user registered: {0}.", "مستخدم جديد مسجل: {0}.", "Nuevo usuario registrado: {0}."),
    (r"Réservation n°(\d+) créée \((.+)\) : en attente de paiement\.", "Booking no. {0} created ({1}): awaiting payment.", "تم إنشاء الحجز رقم {0} ({1}): في انتظار الدفع.", "Reserva n.º {0} creada ({1}): pendiente de pago."),
    (r"Paiement accepté : réservation n°(\d+) confirmée \((.+)\)\.", "Payment accepted: booking no. {0} confirmed ({1}).", "تم قبول الدفع: الحجز رقم {0} مؤكد ({1}).", "Pago aceptado: reserva n.º {0} confirmada ({1})."),
    (r"Paiement refusé pour la réservation n°(\d+)\. Vous pouvez réessayer\.", "Payment declined for booking no. {0}. You can try again.", "تم رفض الدفع للحجز رقم {0}. يمكنك المحاولة مجدداً.", "Pago rechazado para la reserva n.º {0}. Puedes volver a intentarlo."),
    (r"Réservation n°(\d+) \((.*)\) annulée à votre demande\.", "Booking no. {0} ({1}) cancelled at your request.", "تم إلغاء الحجز رقم {0} ({1}) بطلب منك.", "Reserva n.º {0} ({1}) cancelada a petición tuya."),
    (r"Réservation n°(\d+) \((.*)\) annulée par l'administrateur\.", "Booking no. {0} ({1}) cancelled by the administrator.", "ألغى المسؤول الحجز رقم {0} ({1}).", "Reserva n.º {0} ({1}) cancelada por el administrador."),
    (r"Réservation n°(\d+) annulée par le client\.", "Booking no. {0} cancelled by the customer.", "ألغى الزبون الحجز رقم {0}.", "Reserva n.º {0} cancelada por el cliente."),
    (r"(\d\d/\d\d/\d{4} \d\d:\d\d) · (\S+)(?: ·)?", "{0} · {1} ·", "{0} · {1} ·", "{0} · {1} ·"),
    (r"(.+) •••• (\d{4}) \(simulée\)", "{0} •••• {1} (simulated)", "{0} •••• {1} (محاكاة)", "{0} •••• {1} (simulado)"),
    (r"(🔑|🏠) (Location|Immobilier)", "{0} {1}", "{0} {1}", "{0} {1}"),
    (r"(🥉|🥈|🥇) (Bronze|Argent|Or)", "{0} {1}", "{0} {1}", "{0} {1}"),
    (r"Sponsor (Bronze|Argent|Or)", "{0} sponsor", "راعٍ بفئة {0}", "Patrocinador {0}"),
    (r"(\d+) non lues?", "{0} unread", "{0} غير مقروءة", "{0} no leídas"),
]
PATTERNS = [(re.compile("^" + p + "$"), {"en": en, "ar": ar, "es": es}) for p, en, ar, es in _PAT]

# phrases que le JavaScript affiche lui-même
JS_KEYS = ["🎲 Remplir au hasard (test)", "Plus que quelques jours avant <b>2027</b> !",
           "🎉 Bonne année <b>2027</b> ! Toute l'équipe Travel Booking vous souhaite de beaux voyages.",
           "Aucune notification pour l'instant.", "📍 Près de moi", "Préparation du PDF…", "⬇ Télécharger en PDF",
           "La localisation n'est pas disponible dans ce navigateur.",
           "Position refusée ou indisponible : autorisez la localisation dans le navigateur.", "dès", "Photo Unsplash"]
JS_KEYS += [k for k in T if k.startswith(("Feu d'artifice", "Coucher", "Journée", "Crépuscule", "Bungalow", "Soirée",
                                          "Resort", "Ponton", "Piscine", "Nuit", "Matin", "Lever", "Hôtel en", "Hôtel au",
                                          "Fin d'", "Après-midi", "Aube"))]


def get_lang(code):
    return code if code in LANGS else DEFAULT


@lru_cache(maxsize=20000)
def t(text, lang):
    """Traduit une phrase (ou la rend telle quelle si elle est inconnue). Résultat mémorisé."""
    if lang == DEFAULT or not text:
        return text
    key = " ".join(text.split())
    if key in T:
        return T[key][lang]
    for rx, tpl in PATTERNS:
        m = rx.match(key)
        if m:
            return tpl[lang].format(*[t(g or "", lang) for g in m.groups()])
    return text


def js_dict(lang):
    if lang == DEFAULT:
        return {}
    return {k: T[k][lang] for k in JS_KEYS if k in T}


_SKIP = re.compile(r"(<script\b.*?</script>|<style\b.*?</style>|<textarea\b.*?</textarea>|<!--.*?-->)", re.S | re.I)
_TEXT = re.compile(r">([^<>]+)<")
_ATTR = re.compile(r'(\s(?:placeholder|title|aria-label|alt)=")([^"]*)(")')
_TITLE = re.compile(r"(<title>)(.*?)(</title>)", re.S)


def _node(raw, lang):
    if not raw.strip() or "{" in raw:
        return raw
    plain = _html.unescape(raw)
    out = t(plain, lang)
    if out == plain:
        return raw
    lead = raw[:len(raw) - len(raw.lstrip())]
    trail = raw[len(raw.rstrip()):]
    keep_markup = "<b>" in out           # rares phrases du dictionnaire qui contiennent du HTML
    return lead + (out if keep_markup else _html.escape(out, quote=False)) + trail


def translate_html(page, lang):
    if lang == DEFAULT:
        return page
    page = re.sub(r"<textarea\b[^>]*>", lambda m: _ATTR.sub(lambda a: a.group(1) + _node(a.group(2), lang) + a.group(3), m.group(0)), page)
    parts = _SKIP.split(page)
    for i in range(0, len(parts), 2):          # les indices impairs sont les blocs à ne pas toucher
        s = parts[i]
        s = _TEXT.sub(lambda m: ">" + _node(m.group(1), lang) + "<", s)
        s = _ATTR.sub(lambda m: m.group(1) + _node(m.group(2), lang) + m.group(3), s)
        parts[i] = s
    page = "".join(parts)
    return _TITLE.sub(lambda m: m.group(1) + " · ".join(_node(x, lang) for x in m.group(2).split(" · ")) + m.group(3), page)
