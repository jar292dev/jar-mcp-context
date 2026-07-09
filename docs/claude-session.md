creo que necesito utilizar herramientas externas para almacenar el conexto para los agentes de forma organizada, el proyecto es muy grande y se esta volviendo imposible de manejar. que podria usar? podria integrar obsidian en el proyecto usando opencode? es lo mejor?Gestión de contexto para agentes en proyectos grandes
El problema que describes es real y conocido: los agentes pierden contexto, repiten decisiones ya tomadas, o ignoran restricciones arquitectónicas. Vamos por partes.

¿Qué necesitas realmente?
Antes de evaluar herramientas, clarifica qué tipo de "contexto" se está perdiendo:
Tipo de contextoSíntomaSoluciónDecisiones arquitectónicasEl agente propone cambiar Angular por ReactADRs en markdownEstado del proyectoEl agente no sabe qué está hechodecisions.md / status.mdContratos entre serviciosGenera código que rompe la APIOpenAPI specs como fuente de verdadConvenciones de códigoEstilo inconsistente entre sesionesCONVENTIONS.md por servicioMemoria de sesiónRepite preguntas ya respondidasSession files por agente
La mayoría de estos problemas no requieren una herramienta externa — requieren estructura en el propio repo.

Obsidian: ¿vale la pena?
Obsidian es excelente para humanos, pero para agentes tiene problemas concretos:
A favor:

Graph view para navegar relaciones entre decisiones
Dataview plugin para queries sobre notas
Bidirectional links útiles para trazar dependencias

En contra:

Los agentes de opencode leen ficheros, no una UI — Obsidian no añade nada que markdown plano no tenga
El vault de Obsidian es una carpeta de markdowns — puedes usar Obsidian sobre tu .agent/ sin cambiar nada
Añade fricción: necesitas mantener sincronía entre el vault y el repo
No hay integración nativa con opencode

Veredicto: Obsidian como visor de tu .agent/ es perfectamente válido, pero no como herramienta de gestión de contexto para agentes. Los agentes solo necesitan ficheros bien estructurados.

Lo que realmente funciona para opencode
Las herramientas que sí impactan la calidad del contexto agéntico son:
1. Estructura .agent/ bien diseñada (ya la tienes)
El problema suele ser de contenido, no de herramienta. Un decisions.md bien mantenido vale más que cualquier vault.
2. CLAUDE.md / ficheros de instrucciones por directorio
opencode (y la mayoría de agentes) leen automáticamente ficheros de instrucciones en el directorio de trabajo. Un AGENTS.md en la raíz y en cada servicio es el mecanismo más directo.
3. MCP Servers — aquí está la respuesta real
opencode soporta MCP. Hay servidores MCP que sí añaden memoria persistente estructurada:

@modelcontextprotocol/server-filesystem — acceso estructurado al repo, no añade mucho
mem0 — memoria semántica persistente entre sesiones, con búsqueda vectorial
@modelcontextprotocol/server-memory — grafo de conocimiento en memoria (Knowledge Graph MCP oficial de Anthropic)
Chroma MCP — si quieres embeddings sobre tu documentación

4. Context injection en el system prompt del agente
En opencode puedes definir en cada agente qué ficheros se incluyen siempre como contexto. Esto es más fiable que esperar que el agente los busque.

Recomendación concreta para tu caso
Dado tu stack actual, el camino de menor fricción y mayor impacto es:
1. Mantén .agent/ como está — es la decisión correcta
2. Añade un AGENTS.md en la raíz del repo (instrucciones globales)
3. Añade un AGENTS.md en cada servicio (convenciones locales)
4. Integra Knowledge Graph MCP (@modelcontextprotocol/server-memory)
   para que los agentes persistan y consulten decisiones entre sesiones
5. Usa Obsidian encima de .agent/ si quieres un visor visual — cero coste
El Knowledge Graph MCP es especialmente útil porque permite que los agentes escriban entidades y relaciones (decisiones, componentes, dependencias) y las consulten en sesiones futuras, sin que tú tengas que mantener ese estado manualmente.
¿Quieres que profundice en la configuración del Knowledge Graph MCP con opencode, o prefieres revisar primero la estructura de tus AGENTS.md?es importante que todo el contexto quede siempre en localPerfecto, eso simplifica mucho la decisión y descarta servicios cloud como mem0.
Con la restricción de todo local, el mapa queda así:

Opciones 100% locales
1. Knowledge Graph MCP oficial (@modelcontextprotocol/server-memory)

Grafo de entidades y relaciones persistido en un fichero JSON local
Los agentes pueden escribir y consultar decisiones entre sesiones
Zero dependencias externas, corre en Node
El más directo para tu caso

2. Chroma (self-hosted)

Base de datos vectorial local para búsqueda semántica sobre documentación
Útil si el volumen de docs crece mucho y necesitas "encuentra todo lo relacionado con el schema de quinielas"
Más infraestructura a mantener — probablemente prematuro ahora

3. SQLite + MCP

Hay servidores MCP que exponen SQLite como memoria estructurada
Más control que JSON, menos infraestructura que Postgres
Útil si quieres queries complejas sobre el estado del proyecto

4. Ficheros markdown estructurados (lo que ya tienes)

Sin servidor, sin dependencias
Los agentes leen directamente del repo
El límite es que no hay búsqueda semántica ni persistencia automática


Recomendación para tu caso
Fase 1 (ahora): AGENTS.md por servicio + .agent/ bien estructurado
Fase 2 (cuando el contexto manual sea el cuello de botella):
  → Knowledge Graph MCP local sobre un JSON en .agent/memory/graph.json
El Knowledge Graph MCP encaja perfectamente porque:

El fichero JSON vive dentro de tu repo (o fuera si prefieres)
Los agentes escriben entidades (ADR-0050, QuinielaSchema, contract-guard) y relaciones entre ellas
En cada sesión nueva, el agente consulta el grafo antes de actuar
Obsidian puede visualizar ese grafo si instalas el plugin de JSON

¿Arrancamos con la configuración del Knowledge Graph MCP en opencode?me preocupa andar usando herramientas de otros. seria viable crear yo mismo una herramienta similar que funcione mediante mcp?Sí, es totalmente viable y no es tan complejo como parece. El protocolo MCP es simple en su núcleo.

Qué implica construir un MCP server propio
Un MCP server es básicamente un proceso que:

Recibe mensajes JSON por stdio (o HTTP/SSE)
Expone un listado de tools con nombre, descripción y schema de parámetros
Ejecuta la lógica cuando el agente llama a un tool
Devuelve el resultado en JSON

Nada más. No hay magia.

Stack para tu caso
Dado que ya tienes Python en el proyecto, la opción más natural:
python# La librería oficial de Anthropic para construir MCP servers
pip install mcp
El SDK de Python de MCP reduce un server funcional a esto:
pythonfrom mcp.server.fastmcp import FastMCP

mcp = FastMCP("futbol-memory")

@mcp.tool()
def store_decision(key: str, content: str) -> str:
    """Persiste una decisión arquitectónica"""
    # tu lógica aquí
    ...

@mcp.tool()
def get_decision(key: str) -> str:
    """Recupera una decisión por clave"""
    ...

if __name__ == "__main__":
    mcp.run()  # corre por stdio por defecto

Qué herramientas exponer
Para tu caso concreto, un servidor de memoria con estas tools cubriría el 90% de los problemas:
ToolPropósitostore_entityGuarda una entidad (ADR, componente, decisión, contrato)get_entityRecupera una entidad por IDlist_entitiesLista entidades por tipo o tagstore_relationCrea relación entre dos entidadessearch_entitiesBúsqueda por texto en el contenidoget_contextDevuelve contexto relevante dado un tema — el más valioso

Backend de persistencia
Las opciones locales más simples:

JSON + fichero — cero dependencias, suficiente para empezar, vive en .agent/memory/
SQLite — queries más potentes, igualmente local, una sola dependencia
PostgreSQL — ya lo tienes levantado, máxima flexibilidad, pero overkill para memoria de agentes

Para empezar, SQLite es el punto dulce: sin infraestructura adicional, con queries reales.

Dónde vive en el monorepo
Encajaría perfectamente como un servicio más:
services/
  agent-memory/          # nuevo
    src/
      server.py          # MCP server
      storage.py         # SQLite backend
      models.py          # Pydantic schemas
    pyproject.toml
    .venv/
Con su propio pyproject.toml gestionado con uv, igual que analytics e ingestion.

Esfuerzo estimado
FaseTiempo estimadoMCP server básico con 4-5 tools2-3 horasBackend SQLite + schemas Pydantic2-3 horasIntegración y test con opencode1-2 horasTool get_context con búsqueda real2-4 horas
Un MVP funcional en una tarde. La búsqueda semántica (FTS de SQLite o embeddings) es la parte que puede crecer según necesidad.

¿Quieres que diseñemos el spec del servicio siguiendo tu patrón SDD antes de escribir código?me gustaria hacer un experimento con la opcion propia y evaluar la dificultad y utilidad. me gustaria tener una herramienta propia, independiente a cualquier proyecto, que sea un mcp a usar desde opencode, que sea capaz de gestionar el conexto del proyecto en curso. me gustan las opciones con ficheros json o con sqliteBuen enfoque. Independiente del proyecto, reutilizable, tuyo.
Antes de diseñar nada, déjame hacerte unas preguntas para afinar el spec:P: ¿Backend de persistencia?
R: Empezar con JSON y migrar a SQLite despuésP: ¿Qué tipo de contexto es más crítico gestionar? (Selecciona todas las opciones aplicables)
R: Convenciones y reglas del proyecto, Contratos entre servicios, Estado de tareas / progreso, Decisiones arquitectónicas (ADRs)P: ¿Cómo prefieres organizar el contexto?
R: Ambos (global + namespaces por proyecto)Tienes razón, y es una observación importante. El problema tiene dos dimensiones:

El problema real con JSON + markdown
Contenido largo en JSON es horrible:

Un ADR de 200 líneas dentro de un campo "content": "..." con escapes es ilegible para humanos
Editar manualmente es un infierno
Los diffs en git son inútiles
Obsidian u otro visor no puede renderizarlo directamente

Y el JSON crece de forma no manejable:

50 ADRs + convenciones + contratos + tareas en un solo fichero = fichero de miles de líneas
Búsqueda lenta, carga completa en memoria siempre


Una alternativa más robusta: ficheros nativos + índice
En lugar de almacenar el contenido en JSON, el MCP gestiona ficheros reales y mantiene solo el índice y metadatos en JSON:
~/.agent-memory/
  global/
    index.json                  # solo metadatos, nunca contenido
    decisions/
      ADR-0001-auth-strategy.md
      ADR-0002-database.md
    conventions/
      typescript-style.md
    contracts/
      backend-api-v1.yaml       # cualquier formato
  projects/
    futbolbigdata/
      index.json
      decisions/
        ADR-0050-quiniela-schema.md
      conventions/
        angular-conventions.md
      contracts/
        analytics.openapi.yaml
      tasks/
        sprint-01.md
El index.json solo guarda metadatos:
json{
  "decisions": {
    "ADR-0050": {
      "title": "Quiniela schema design",
      "file": "decisions/ADR-0050-quiniela-schema.md",
      "tags": ["database", "schema"],
      "created_at": "...",
      "updated_at": "..."
    }
  }
}

Qué ganas con este enfoque
AspectoJSON puroFicheros + índiceEdición manualHorribleEditas el .md directamenteLegibilidadEscapes por todos ladosMarkdown nativoVisualizaciónSolo con toolingObsidian, cualquier editorGit diffsInútilesPerfectosFormatos mixtosSolo texto.md, .yaml, .json, .sqlBúsquedaEn memoria sobre JSONgrep o índice por palabrasMigración a SQLiteContenido en BDSolo mueves el índice, los ficheros no cambian

Impacto en el diseño del MCP
Los tools cambian ligeramente pero el contrato externo es casi idéntico:

store_entry — crea el fichero y actualiza el índice
get_entry — lee el fichero, devuelve contenido real
get_context — busca en índice + lee ficheros relevantes
search_entries — búsqueda de texto sobre los ficheros (simple str.find o FTS)

El agente nunca ve la diferencia. Lo que cambia es el backend.

Y la migración a SQLite también mejora
Cuando llegue SQLite, el contenido sigue siendo ficheros — SQLite solo reemplaza el index.json por una tabla con metadatos y rutas. Los ficheros nunca se tocan.

Este enfoque es más trabajo inicial pero mucho más sostenible. ¿Te convence la dirección, o quieres explorar alguna variante antes de rediseñar el spec?


---

me gusta mas este enfoque, pero me preocupa que cuando el agente lo pida le llegue todo el contexto, y que el agente sea capaz de enviar los cambios

Dos problemas distintos y ambos tienen solución concreta.

Problema 1: "le llega todo el contexto"
El riesgo real es saturar la ventana de contexto del agente con información irrelevante. La solución es que get_context nunca devuelva contenido completo por defecto — solo devuelva metadatos + resumen, y el agente pida explícitamente lo que necesita.

Flujo de dos pasos:

Agente: get_context(project="futbolbigdata", topic="quiniela schema")

MCP devuelve:
{
  "matches": [
    { "id": "ADR-0050", "title": "Quiniela schema design", "category": "decisions",
      "tags": ["database", "schema"], "summary": "10-table schema across four layers..." },
    { "id": "angular-conventions", "title": "Angular conventions", "category": "conventions",
      "summary": "Standalone components, signals, no NgModules..." }
  ],
  "hint": "Use get_entry to retrieve full content of specific entries"
}

Agente: get_entry(project="futbolbigdata", category="decisions", id="ADR-0050")

MCP devuelve: contenido completo del fichero
El agente decide qué leer. El MCP nunca empuja contenido que no se ha pedido explícitamente.

El summary puede ser:

Las primeras N líneas del fichero (simple y fiable)
Un campo description del frontmatter YAML del markdown
Ambos como fallback
markdown
---
id: ADR-0050
title: Quiniela schema design
tags: [database, schema]
description: 10-table schema across four layers for quiniela data management
---

# ADR-0050 ...
Esto te da control total sobre qué resumen ve el agente sin procesar el fichero completo.

Problema 2: "que el agente sea capaz de enviar los cambios"
Dos casos distintos:

Caso A — El agente modifica un fichero existente

El agente envía el contenido nuevo completo y el MCP sobreescribe:

Agente: update_entry(project="futbolbigdata", category="decisions", 
                     id="ADR-0050", content="# ADR-0050\n\n...")
El MCP escribe el fichero y actualiza updated_at en el índice. Simple.

Caso B — El agente crea una entrada nueva

Agente: store_entry(project="futbolbigdata", category="decisions",
                    id="ADR-0051", title="...", content="...", tags=[...])
El MCP genera el fichero con frontmatter automático y lo registra en el índice.

El set de tools revisado
LECTURA (bajo coste de contexto):
  get_context(project, topic)        → metadatos + summaries, nunca contenido completo
  list_entries(project?, category?, tags?)  → solo metadatos
  get_entry(project?, category, id)  → contenido completo de UN fichero

ESCRITURA:
  store_entry(project?, category, id, title, content, tags?)   → crea fichero + índice
  update_entry(project?, category, id, content?, tags?, title?) → actualiza fichero + índice
  delete_entry(project?, category, id)                          → elimina fichero + índice

GESTIÓN:
  init_project(name, description?)   → crea estructura de directorios + index.json vacío
  list_projects()                    → lista proyectos registrados
Flujo completo de una sesión típica
1. Agente arranca sesión
   → get_context(project="futbolbigdata", topic="lo que va a trabajar")
   → recibe lista de entradas relevantes con summaries

2. Agente lee lo que necesita
   → get_entry(...) para 1-3 entradas concretas

3. Agente trabaja

4. Agente persiste lo aprendido o modificado
   → update_entry(...) si modificó algo existente
   → store_entry(...) si hay una decisión nueva

5. Fin de sesión — el contexto queda en ficheros legibles por humanos
Con esto el MCP es quirúrgico: el agente tira exactamente lo que necesita, no más. ¿Seguimos con la implementación sobre este diseño?

como convive esta opcion con el uso de SDD mediante ficheros specs en el proyecto y la generacion de planes de implementacion?

Buena pregunta, porque si no se define bien el límite aparece duplicación y los agentes no saben dónde mirar.

El problema de la duplicación
Sin límite claro, un agente podría encontrar la misma decisión en tres sitios:

.agent/specs/quiniela-domain.spec.md en el repo
.agent/memory/decisions.md en el repo
~/.agent-memory/projects/futbolbigdata/decisions/ADR-0050.md en el MCP
Eso es peor que no tener nada.

El principio que resuelve esto
El repo es la fuente de verdad. El MCP es el índice navegable.

Cada cosa tiene una única responsabilidad:

Dónde	Qué vive ahí	Quién lo escribe	Quién lo lee
.agent/specs/	Qué debe hacer el sistema (estable, aprobado por humano)	Humano + agente	Agentes de build
.agent/plans/	Cómo lo va a hacer el agente (efímero, desechable)	Agente	Solo el agente que lo generó
.agent/memory/decisions.md	Índice navegable de ADRs (resúmenes, punteros)	Agente	Agentes, humano
docs/	ADRs completos, arquitectura, contratos	Humano + agente	Todo
~/.agent-memory/	Punteros a todo lo anterior + metadatos	MCP	Agentes vía MCP
El MCP no duplica contenido — almacena la ruta al fichero real en el repo.

Cómo funciona en la práctica
El campo file de cada entrada MCP apunta al fichero real:

json
{
  "id": "ADR-0050",
  "title": "Quiniela schema design",
  "tags": ["database", "schema"],
  "description": "10-table schema across four layers",
  "file": "/home/jar/projects/futbolbigdata/docs/ADR-0050-quiniela-schema.md",
  "created_at": "..."
}
Cuando el agente llama a get_entry, el MCP lee ese fichero del disco y devuelve su contenido. El fichero vive en el repo, versionado en git, editable por humanos. El MCP solo sabe dónde está.

Para specs y planes funciona igual:

json
{
  "id": "quiniela-domain-spec",
  "category": "specs",
  "file": "/home/jar/projects/futbolbigdata/.agent/specs/quiniela-domain.spec.md"
}
Flujo SDD con MCP integrado
HUMANO define spec
  → crea .agent/specs/quiniela-ingestion.spec.md
  → registra en MCP: store_entry(category="specs", id="quiniela-ingestion-spec",
                                  file="...ruta absoluta...")

AGENTE arranca sesión de implementación
  → get_context(topic="quiniela ingestion")
  → MCP devuelve: spec relevante, ADRs relacionados, convenciones del servicio
  → get_entry("quiniela-ingestion-spec") → lee el fichero del repo
  → genera .agent/plans/session-001-quiniela-ingestion.plan.md
  → registra el plan en MCP: store_entry(category="plans", ...)

AGENTE implementa
  → si toma una decisión nueva: store_entry(category="decisions", ...)
    con fichero en docs/ADR-XXXX.md que también crea

AGENTE termina sesión
  → update_entry(plan, status="completed")
  → el spec sigue intacto en el repo
  → el plan es desechable pero queda registrado
Qué registrar en el MCP y qué no
REGISTRAR en MCP:
  ✓ ADRs (puntero a docs/)
  ✓ Specs de dominio y por servicio (puntero a .agent/specs/)
  ✓ Contratos OpenAPI (puntero a docs/contracts/)
  ✓ Convenciones por servicio
  ✓ Estado de tareas / progreso de jornadas de trabajo
  ✗ Plans (efímeros, no merece la pena indexar)
  ✗ Ficheros de código fuente
  ✗ Changelogs
La ventaja clave
El MCP convierte esto:

Agente: "¿dónde están las convenciones de Angular, los ADRs 
         relacionados con el schema y el spec de ingestion?"
→ busca en .agent/, docs/, README, pregunta al humano
En esto:

Agente: get_context(project="futbolbigdata", topic="angular ingestion schema")
→ recibe lista precisa con rutas, summaries y tags
→ lee exactamente lo que necesita
El SDD no cambia. El MCP es la capa de orientación que evita que el agente pierda tiempo buscando o ignorando contexto existente.

¿Con este modelo de convivencia claro arrancamos el spec formal del MCP y su implementación?

aqui veo confusion tuya. antes me proponias que el mcp almacenase los ficheros .md con el contexto y el indice, ahora me dices que el mcp solo trata de ser un indice de lo que existe en el repo... veo probable duplicacion de contexto

Tienes razón, me contradije. Vamos a resolver la ambigüedad eligiendo una postura clara.

Las dos opciones reales, sin mezclar
Opción A — MCP como almacén independiente

Los ficheros de contexto viven en ~/.agent-memory/, fuera del repo
El repo no tiene .agent/memory/ ni decisions.md
El MCP es la única fuente de verdad para el contexto de agentes
Los specs y planes siguen en el repo (son artefactos SDD, no contexto)
Opción B — MCP como índice del repo

Los ficheros de contexto viven en el repo (docs/, .agent/)
El MCP solo guarda metadatos y rutas, nunca contenido
El repo es la única fuente de verdad
El MCP es un buscador, no un almacén
El problema de cada una
Opción A — ¿Dónde viven los ADRs entonces? Si están solo en ~/.agent-memory/ no están en git, no tienen historial, el humano no los revisa en el repo. Los ADRs son artefactos del proyecto, no solo contexto de agentes.

Opción B — El MCP añade poco valor real. Un agente con acceso al filesystem ya puede leer docs/ y .agent/. El índice ayuda pero no justifica construir un MCP propio.

La tensión real
El problema de fondo es que algunas cosas son artefactos del proyecto (ADRs, specs, contratos) y otras son solo contexto de agentes (estado de sesión, progreso, notas de trabajo).

Mezclarlos en el mismo sistema genera la confusión que describes.

Una postura limpia
Separar por naturaleza, no por herramienta:

ARTEFACTOS DEL PROYECTO → siempre en el repo, versionados en git
  docs/ADR-*.md
  docs/contracts/*.yaml
  .agent/specs/*.spec.md
  .agent/memory/decisions.md   ← resumen navegable, en el repo

CONTEXTO EFÍMERO DE AGENTES → en el MCP, fuera del repo
  Estado de sesiones
  Progreso de tareas
  Notas de trabajo entre sesiones
  Decisiones menores no dignas de ADR
El MCP deja de intentar gestionar lo que ya gestiona bien el repo, y se especializa en lo que el repo gestiona mal: el estado vivo y efímero entre sesiones de agentes.

¿Te convence esta separación, o prefieres replantear desde otro ángulo?

si, literalmente quiero que el mcp almacene todo lo que no queda reflejado en los ficheros del proyecto para que no se pierda

Perfecto. Eso es una definición clara y limpia.

La responsabilidad del MCP redefinida
El MCP captura lo que ocurre entre sesiones y no merece un fichero en el repo.

EN EL REPO (artefactos formales, versionados en git)
  docs/ADR-*.md                     → decisiones arquitectónicas formales
  docs/contracts/*.yaml             → contratos entre servicios
  .agent/specs/*.spec.md            → specs aprobados por humano
  .agent/memory/decisions.md        → índice navegable de ADRs

EN EL MCP (contexto vivo, efímero, entre sesiones)
  Estado y progreso de tareas
  Decisiones menores tomadas durante implementación
  Problemas encontrados y cómo se resolvieron
  Contexto de sesión: qué se hizo, qué quedó pendiente
  Notas que el agente quiere recordar en la próxima sesión
  Patrones observados que aún no merecen un ADR
Cómo fluye en la práctica
INICIO DE SESIÓN
  Agente: get_context(project="futbolbigdata", topic="ingestion quiniela")
  MCP devuelve: tareas pendientes, problemas abiertos, 
                notas de la sesión anterior, decisiones menores relevantes

DURANTE LA SESIÓN
  Agente toma una decisión menor:
    → store_entry(category="notes", ...)   en el MCP, sin tocar el repo

  Agente resuelve un problema difícil:
    → store_entry(category="problems", id="celery-redis-timeout", ...)

  Agente detecta patrón repetido:
    → store_entry(category="patterns", ...)

FIN DE SESIÓN
  Agente: store_entry(category="sessions", id="session-2025-01-15",
                      content="Qué se hizo, qué quedó abierto, qué recordar")

CUANDO ALGO MADURA
  Humano o agente promueve una nota del MCP a ADR formal en el repo
  → El MCP no necesita borrarlo, simplemente pierde relevancia
Categorías del MCP
sessions/      → resumen de cada sesión de trabajo
tasks/         → estado y progreso de tareas
problems/      → problemas encontrados y soluciones aplicadas
notes/         → decisiones menores, observaciones, contexto rápido
patterns/      → patrones emergentes que aún no son ADR
Tools resultantes
get_context(project, topic)              → todo lo relevante para arrancar sesión
store_entry(project, category, id, 
            title, content, tags?)       → guarda cualquier tipo de entrada
update_entry(project, category, id, ...) → actualiza entrada existente
get_entry(project, category, id)         → recupera entrada completa
list_entries(project, category?, tags?)  → lista con metadatos, sin contenido
delete_entry(project, category, id)      → elimina entrada

init_project(name, description?)         → inicializa namespace del proyecto
list_projects()                          → lista proyectos registrados
Sin ambigüedad. Sin duplicación. ¿Arrancamos la implementación?

generame el spec completo del proyecto y su documentacion propia necesaria (agents, readme, docs/). documenta bien la comunicacion de entrada y salida del mcp

Voy a generar toda la estructura del proyecto. Déjame leer primero el skill de frontend-design por si aplica, aunque esto es principalmente documentación