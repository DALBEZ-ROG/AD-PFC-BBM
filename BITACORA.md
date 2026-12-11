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

Con ayuda de Claude armé el servicio de Solicitudes en FastAPI con cuatro rutas del contrato de la TL-03, el Dockerfile multietapa, el de una sola etapa y el compose con la base y Portainer. Lo levanté desde una copia limpia y probé las rutas. También hice la carátula.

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
