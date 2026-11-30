# Glosario UEDAIP → castellano

Criterio: **terminología oficial de Blizzard (StarCraft Remastered, esES)**. Fuente: `official/esES`
(extraído del CASC del juego con `tools/casc.py`) y `official/glosario_unidades.json`.
Si una frase del mod es la original de Blizzard, se usa la traducción oficial tal cual
(los mapas del mod conservan los mismos números de texto que los originales).

## Facciones y organizaciones
| Inglés | Castellano |
|---|---|
| UED / United Earth Directorate | DUT / Directorio de la Unión Terrestre |
| Terran Dominion | Dominio terran |
| Kel-Morian Combine | Asociación Kel-Morian |
| Brood (Garm Brood…) | Prole (Prole Garm…) |
| Tribe | Tribu |
| Confederate | confederado |

## Personajes y rangos
- Adjutant → **Ayudante** (femenino: «Ayudante activada»).
- En el tratamiento directo los rangos van con mayúscula, como en el oficial: «Capitán», «Teniente», «Almirante».
- Fuera del tratamiento, en minúscula: «el almirante DuGalle», «el vicealmirante Stukov».
- Nombres propios sin traducir, salvo Fenix → **Fénix**.
- Los militares hablan de **usted**. Las presentaciones de campaña tutean al jugador («tu misión»), como en el oficial.

## Unidades y términos (selección)
| Inglés | Castellano | | Inglés | Castellano |
|---|---|---|---|---|
| Marine | Soldado | | Hunter Killer | Cazador asesino |
| Vulture | Buitre | | Overmind | Supermente |
| Spider Mines | Minas araña | | Nydus Canal | Red nydus |
| Dropship | Nave de evacuación | | Dark Templar | Templario tétrico |
| Valkyrie | Valkiria | | Reaver | Conceptor |
| Comsat Station | Estación de telecomunicaciones | | Overlord | Superamo |
| Barracks | Barracón | | Creep | biomateria |
| EMP Shockwave | Onda de choque EMP | | Stasis Field | Campo de estasis |
| Yamato Gun | Cañón yamato | | Defiler | Corruptor |
| SCV | VCE | | Broodling | Cría |

## Términos propios de UEDAIP (decididos el 29-nov-2026)
| Inglés | Castellano | Nota |
|---|---|---|
| Phantom | Phantom (PHANTOM como hablante) | NO «Fantasma», que es el Ghost |
| Skywing, Panzer, Todesritter, Valhalla, Schmalturm | sin traducir | nombres propios de unidades |
| Scorpion | Escorpión | |
| Steel Legionnaire / Legionnaire | Legionario de acero / LEGIONARIO | |
| EMP Soldier / Trooper | Soldado EMP | |
| Revenant | Renacido | |
| Hornet | Avispón | |
| Sentry "Mirage" / "Star Seraph" / "Pacifier" | Centinela "Espejismo" / "Serafín Estelar" / "Pacificador" | |
| Judicator | Judicator | como el oficial |
| Queen of Blades | Reina de Espadas | oficial |
| Unclean Ones | Impuros | |
| frames (en descripciones) | fotogramas | |
| Special Credit | Mención especial | créditos del nombre de mapa |
| BONUS OBJECTIVE | OBJETIVO ADICIONAL | |
| «UED X» | «X del DUT» | |
- Comillas: en los mapas, rectas ("…"); las fuentes de los mapas oficiales no usan «».

## Interfaz
- End of Briefing → «Fin del informe.»
- NEW MISSION OBJECTIVE → «OBJETIVO ADICIONAL DE LA MISIÓN:»
- Objetivos en infinitivo: «- Destruir el centro de mando enemigo.»
- Botones de menú: los del juego en castellano (FINALIZAR MISIÓN, SUBTÍTULOS ACTIVADOS…). Si hay duda, se busca en `official/esES/rez/*.ui.json`.
- HINT → CONSEJO.

## Formato
- Transmisiones: en la tabla se escribe «NOMBRE\ntexto». El inyector reparte las líneas con la sangría del mod.
- Códigos de color (`\u0004`, `\\4…\\1`) y escapes (`\"`) se conservan tal cual.

## Campañas originales (rama vanilla, 30-nov-2026)
Títulos de misión: los oficiales del menú (`GLUHIST`) cuando la misión existe en el
original (Hogar, Cazadores de las sombras, En el ojo del huracán, Egresión, El templario
tétrico…); oficiales también: Un trago amargo (Biting the Bullet), Operación: Grito silencioso;
nuevos del mod: La revuelta de Antiga, Día de Año Nuevo, Asimilación. Campañas: Rebelión, La Supermente, El ocaso.

| Inglés | Castellano | Nota |
|---|---|---|
| Raynor's Raiders / Raynors Riders | Asaltantes de Raynor | RAIDERS MARINE → SOLDADO ASALTANTE |
| Cerebrate / Chrysalis | cerebrado / crisálida | oficial |
| Executor / Conclave / Praetor | Ejecutor / Cónclave / pretor | oficial |
| Advisor (hablante) | AYUDANTE | |
| HINT / TIP / NOTE | CONSEJO / CONSEJO / NOTA | el oficial de vanilla usa PISTA; se unifica con BW |
| Impaler / Gorger / Escort | empalador / glotón / escolta | unidades del mod (Lurker, Devourer, Corsair) |
| Khalai Remnants / Expeditionary Force | Remanentes khalai / Fuerza expedicionaria | nombres de bando |
| Dominion Garrison / UED Garrison | Guarnición del Dominio / Guarnición del DUT | |
| Hand of Daggoth / Fleet of the Matriarch | Mano de Daggoth / Flota de la Matriarca | |
| Former Colonial Militia | Antigua milicia colonial | |
| Zerg Pioneer Hatchery | Criadero pionero zerg | |

## Mapas empaquetados (.scx) y rama beyond (30-nov-2026)
Sin traducción oficial: traducidos desde cero. Recall (habilidad del árbitro) → **Llamada**
(oficial; «Árbitro de llamada»).

| Inglés | Castellano | Nota |
|---|---|---|
| Enslavers / Dark Vengeance | Esclavizadores / Venganza tétrica | campaña extra |
| Schezar's Scavengers | Carroñeros de Schezar | |
| Episode N | Episodio N | El rescate, Jurado dividido, Némesis, Medidas desesperadas, Giro inesperado, Ajuste de cuentas |
| Combining Forces | Unión de fuerzas | beyond 1 (también en su pantalla de carga) |
| Finale / Interbellum / The War | Final / Interbellum / La guerra | menú de beyond |
| The Invasion / Shadowplay / Reflections | La invasión / Juego de sombras / Reflexiones | |
| Peacekeeper | Pacificador del DUT | |
| Feral Zerg / Primal Cerebrate / Spawnsire | Zerg salvajes / Cerebrado primigenio / Engendrador | |
| Psi Dominator / Cultist / Board Member | Dominador psiónico / Cultista / Miembro del Consejo | |
| Ulrezaj's Shade, Fist, Wrath… | Sombra, Puño, Ira… de Ulrezaj | |
| Unidad «Hero» | «<unidad> héroe» | Dragón héroe |
