# Bitácora del equipo BCCP

## Miércoles 18 de noviembre de 2026

Este día trabajamos cada uno desde su casa y nos coordinamos por WhatsApp y GitHub. Estuvimos Dariem Benites, Jilmar Cedeño, Mario Castro y yo, Steven Pozo.

Lo primero fue ponernos de acuerdo en qué íbamos a construir: un sistema para gestionar los documentos de las pre-sustentaciones de los trabajos de titulación de la UTEQ. Luego repartimos los roles. Dariem se encargará de la arquitectura, Mario del desarrollo, Jilmar de la calidad y yo de la documentación.

Después pusimos orden en el repositorio y el tablero del proyecto. Cada uno trabajará en su propia rama y los cambios llegarán a `main` solo mediante pull requests. Además, protegimos la rama principal para que nadie pueda subir algo directo por error. También revisamos las fechas: la entrega E1 vence en el SGA el domingo 22 de noviembre a las 23:59, así que decidimos seguir adelante sin esperar las actividades formativas FORM-TL-02 y FORM-IC-01.

Dejamos lista la entrevista con la Ing. Nancy Rodríguez, programada para el jueves 19 a las 15:00, y quedamos en llevar impresos el acta y el consentimiento. Además, cada uno identificó un riesgo a partir de su caso de FORM-AC-01, y Jilmar reunió los cinco en la sección correspondiente.

Mientras trabajábamos nos dimos cuenta de que Dariem y Mario podían terminar editando el mismo archivo de los ADR, y eso nos iba a dar conflictos. Para evitarlo, dividieron el contenido en dos archivos. Jilmar, por su parte, dejó por ahora los enlaces de las fuentes de riesgos mientras se añadían las claves bibliográficas. Antes de hacer el merge también corregimos algunos títulos, el nombre de un autor en la bibliografía y el apellido de Dariem en R03.

## Jueves 19 de noviembre de 2026

Hoy hicimos la entrevista con la Ing. Nancy Rodríguez para entender mejor cómo funciona el proceso de pre-sustentación y obtener la información que necesitamos para definir los requisitos del sistema. Estuvimos los cuatro: Dariem, Jilmar, Mario y yo.

Tuvimos un descuido: durante la conversación nadie tomó notas y tampoco llenamos el acta en el momento. Para arreglarlo, cada uno puso en común lo que recordaba y armamos un resumen, que Mario revisará primero. Después se lo enviaremos a la ingeniera para que corrija cualquier dato, complete su cargo y el lugar de la entrevista, y confirme el contenido con su firma y su autorización de publicación.

### Viernes 20 de noviembre de 2026

A las 21:12 nos reunimos por Zoom. Participamos Dariem Benites, Jilmar Cedeño, Mario Castro y yo, Steven Pozo.

En esta sesión trabajamos en Miro, donde dibujamos un bosquejo de nuestro sistema distribuido. Fue solo un primer borrador para ordenar las ideas, así que todavía no es el diagrama definitivo y lo iremos afinando en las próximas sesiones.

También tomamos una foto en la que se ve el bosquejo, para dejar constancia de cómo quedó en esta primera versión.

### Sábado 21 de noviembre de 2026

Hoy no tuvimos reunión del equipo porque fue feriado, así que cada uno siguió trabajando por su cuenta en sus tareas.

Por mi parte, corregí el formato de la HU-01 y dejé claro que la Ing. Nancy Rodríguez confirmó el resumen de la entrevista en persona. Con esos cambios se fusionó el PR #42. También avancé con el resumen ejecutivo para la entrega final.

### Domingo 22 de noviembre de 2026

A las 11:00 nos reunimos por Zoom los cuatro integrantes: Dariem Benites, Jilmar Cedeño, Mario Castro y yo, Steven Pozo. En esta reunión grabamos el video final del proyecto y logramos terminarlo.

## GA-PE-U2: contenerización del microservicio (equipo BBM)

### Miércoles 9 de diciembre de 2026

Dariem Benites. Repartimos el trabajo: yo hago el microservicio, el Dockerfile, el docker-compose y el experimento B1; Erwin hace la colección de Postman y el B2; Elian hace el gateway Nginx, el B3 y el script de análisis.

Armé el servicio de Solicitudes en FastAPI con cuatro rutas del contrato de la TL-03, el Dockerfile multietapa, el de una sola etapa y el compose con la base y Portainer. Lo levanté desde una copia limpia y probé las rutas. También hice la carátula.

### Jueves 10 de diciembre de 2026

Dariem Benites. Antes de medir el B1 escribí las hipótesis:

- H1a. La imagen multietapa pesa al menos un 50 % menos que la de una sola etapa, porque solo lleva Python slim y las librerías instaladas, sin compiladores.
- H1b. Sin caché, las dos tardan parecido en construirse, porque las dos instalan las mismas dependencias.
- H1c. Con caché, después de cambiar una línea del código, las dos se reconstruyen en pocos segundos, porque solo se repite la copia de `app/`.
- H1d. Las dos tardan lo mismo en quedar healthy, porque ejecutan el mismo código.

Problema resuelto: el PDF de ejemplo del reporte de URKUND se guardaba en Git como texto y cambiaba al clonarlo en Windows. Agregué un `.gitattributes` para que los PDF y las imágenes se traten como binarios.

Corrimos el B1 en mi laptop entre las 22:18 y las 22:20, con 3 repeticiones por variante. Lo que salió frente a las hipótesis:

- H1a se cumple: la imagen multietapa pesa 246,5 MB y la de una etapa 1516,1 MB, un 83,7 % menos.
- H1b no se cumple del todo: sin caché, la multietapa tardó en promedio 14,82 s y la de una etapa 12,21 s. La multietapa tarda unos 2,6 s más porque tiene que armar una segunda etapa y copiar el entorno virtual.
- H1c se cumple: con caché, las dos se reconstruyeron en poco más de 1 s (1,17 s y 1,22 s).
- H1d se cumple: las dos quedaron healthy en 1,59 s en promedio.

Los datos están en `data/b1_multietapa.csv` y el entorno de la medición en `data/entorno-b1-dari.txt`.

### Miércoles 9 de diciembre de 2026

Elian Mendoza. Agregué el gateway Nginx delante del servicio de Solicitudes y cambié el compose para que el API pueda tener varias réplicas y solo el gateway publique el puerto 8080. Lo levanté y lo escalé a 3 réplicas.

Problemas resueltos: el gateway no arrancaba porque el puerto 8080 ya lo usaba un contenedor de otro proyecto mío, así que lo detuve. Después el gateway no encontraba el nombre `solicitudes`, porque había quedado mal conectado a la red tras ese primer fallo; lo recreé con `docker compose up -d --force-recreate gateway` y ya repartió las peticiones entre las 3 réplicas.

### Jueves 10 de diciembre de 2026

Elian Mendoza. Subí el script del B3 antes de correrlo. Para no afectar las mediciones apagué los contenedores de mi otro proyecto. Corrí el B3 en mi PC a las 21:10: con 1 y con 3 réplicas, 3 veces 1000 solicitudes con 20 clientes a la vez. Resultados en promedio:

- 1 réplica: 116,8 solicitudes por segundo, latencia media de 171,2 ms y percentil 95 de 219 ms.
- 3 réplicas: 246,1 solicitudes por segundo, latencia media de 81,4 ms y percentil 95 de 242 ms.
- No hubo errores en ninguna corrida.

Con 3 réplicas el sistema atendió 2,1 veces más solicitudes por segundo y la latencia media bajó a menos de la mitad. El percentil 95 subió un poco porque las 3 réplicas comparten el mismo procesador de mi PC.

Los datos están en `data/b3_escalado.csv` y el entorno de la medición en `data/entorno-b3.txt`.

### Viernes 11 de diciembre de 2026

Elian Mendoza. Problema resuelto: al unir mi rama con `main` hubo un conflicto en `data/SHA256SUMS`, porque Dari y yo habíamos subido cada uno el archivo con la huella de su propio CSV. Lo regeneré con las huellas de los dos CSV y fusioné mi PR #2.

### Miércoles 9 y jueves 10 de diciembre de 2026

Erwin Bueno. Subí la colección de Postman que preparó Dari, con pruebas del código de estado y de la estructura de cada respuesta, y la llamada sin token. La corrí en el Runner en mi PC y pasaron las 18 pruebas.

Problema resuelto: la primera corrida falló en `PUT …/reporte-urkund` con 400 `REPORTE_INVALIDO`, aunque el PDF estaba bien. Postman no lee archivos fuera de su carpeta de trabajo y mandaba el campo vacío. Puse `docs/api` como carpeta de trabajo en la configuración de Postman, volví a adjuntar el PDF y pasó.

El jueves subí el script del B2 con estas hipótesis, antes de correrlo:

- H2a. Con la base detenida, el API responde 500 `ERROR_INTERNO` en menos de 5 s, sin quedarse colgado, y el contenedor queda `unhealthy` en menos de 40 s, porque el HEALTHCHECK revisa cada 10 s y falla tras 3 intentos.
- H2b. Si muere el proceso del servicio, `restart: unless-stopped` lo levanta y queda `healthy` otra vez en menos de 15 s en promedio.

### Viernes 11 de diciembre de 2026

Erwin Bueno. Corrí el B2 en mi PC entre las 22:56 y las 23:01, con 5 repeticiones. Antes tomé a mano la captura de la caída, porque el script vuelve a levantar la base apenas el servicio queda `unhealthy` y no da tiempo de capturarla durante la corrida. Lo que salió frente a las hipótesis:

- H2a se cumple. En las 5 repeticiones el API respondió 500 `ERROR_INTERNO` con el mensaje «La base de datos no responde», en 3,03 s en promedio. El servicio se vio `unhealthy` a los 28,66 s en promedio (entre 27,88 y 31,4 s).
- H2b se cumple. Después de matar el proceso, Docker lo reinició y quedó `healthy` en 2,61 s en promedio (entre 2,56 y 2,64 s). El contador de reinicios de Docker subió de 1 a 5.
- Algo que no estaba en las hipótesis: cuando la base vuelve, el API tarda bastante distinto en responder 200 otra vez, entre 0,44 y 18,85 s (11,16 s en promedio). Creemos que depende de en qué momento reintenta el pool de conexiones del servicio, pero no lo medimos.

Problemas resueltos: Docker Desktop estaba cerrado y `docker compose` no conectaba; lo abrí y esperé a que el motor arrancara. Después `python` abría el acceso directo de la Microsoft Store en lugar de Python; corrí el script con el lanzador `py` (Python 3.13.7).

Los datos están en `data/b2_recuperacion.csv`, su huella en `data/SHA256SUMS` y el entorno de la medición en `data/entorno-b2.txt`. Las huellas del B1 y del B3 siguen iguales.

### Sábado 12 y domingo 13 de diciembre de 2026

Erwin Bueno. El sábado escribí en el informe las secciones de resultados y discusión del B2 (`07b-resultados-b2.tex` y `08b-discusion-b2.tex`), con el entorno de mi PC, las tablas y el gráfico que generó el script de Elian y mis dos capturas.

Problema resuelto: la tabla de respuestas del B2 tiene solo tres columnas y la macro `\tabla` la estiraba al ancho de la página, así que se veía enorme. La puse en un entorno `table` normal, sin `\resizebox`.

El domingo revisé la redacción de todas las secciones del informe. No cambié datos, números, figuras ni referencias. De paso corregí tres cosas: el protocolo del B1 decía que las variantes se alternaban pero siempre iba primero la de una etapa, los resultados hablaban de tres contenedores cuando con el gateway son cuatro, y el entorno del B2 estaba en la sección de resultados y no en la de protocolo, como en B1 y B3. También actualicé la declaración de uso de IA y grabé mi parte del video: la colección de Postman corriendo en vivo y la caída y recuperación del servicio del B2.

### Domingo 13 de diciembre de 2026

Dariem Benites. Grabé mi parte del video: la arquitectura, el despliegue con `docker compose up`, Portainer, el Dockerfile y los resultados del B1. También subí a YouTube el video con las tres partes.
