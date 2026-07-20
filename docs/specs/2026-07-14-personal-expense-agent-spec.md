# Especificación de producto: Agente personal para administrar gastos

**Estado:** Alcance del piloto cerrado  
**Fecha:** 2026-07-14  
**Idioma y mercado inicial:** Español de Chile (`es-CL`), pesos chilenos (`CLP`)  
**Fuente de descubrimiento:** `brainstorms/2026-07-14-personal-expense-agent-discovery.md`

## 1. Resumen ejecutivo

Se construirá una aplicación local para una persona que desea ordenar y comprender sus gastos personales. El usuario importará semanalmente archivos CSV o Excel descargados desde sus bancos. La aplicación recordará cómo interpretar cada formato, evitará duplicados, clasificará movimientos, comparará los gastos con el presupuesto y detectará suscripciones u oportunidades de ahorro.

El producto resolverá tres problemas principales:

- El tiempo invertido en consolidar y clasificar movimientos manualmente.
- La dificultad para comprender por qué cambia el gasto mensual.
- La pérdida de dinero por suscripciones olvidadas, aumentos y cobros duplicados.

El valor entregado será una revisión financiera personal más rápida, trazable y accionable. Los cálculos serán determinísticos y auditables. Un asistente basado en LLM explicará resultados y propondrá acciones utilizando únicamente información mínima y anonimizada. El producto no ejecutará pagos, transferencias, cancelaciones ni otras operaciones financieras.

## 2. Contexto y problema

### 2.1 Situación actual

Una persona puede mantener cuentas y tarjetas en más de una institución. Cada banco entrega archivos con columnas, signos, fechas y descripciones diferentes. Para entender sus gastos, el usuario normalmente debe consolidar información en una hoja de cálculo, corregir duplicados, categorizar manualmente y comparar totales.

### 2.2 Dolor principal

- El proceso de revisión es repetitivo y consume tiempo.
- Las categorías cambian entre períodos o dependen de reglas manuales frágiles.
- Los pagos de tarjetas y transferencias propias pueden contarse dos veces.
- Las suscripciones se mezclan con otros gastos y sus aumentos pasan inadvertidos.
- Los reportes muestran cifras, pero no explican qué movimientos originaron una variación.

### 2.3 Limitaciones actuales

- Los archivos bancarios no tienen un formato común.
- La importación será manual; la información no estará actualizada en tiempo real.
- El piloto utilizará una sola moneda y un solo usuario.
- El asistente externo no podrá recibir datos bancarios sin anonimización.
- La seguridad de acceso dependerá de la cuenta y permisos del sistema operativo.

### 2.4 Oportunidad

Automatizar la preparación y revisión de los movimientos permite que el usuario dedique su tiempo a decidir. Una combinación de reglas determinísticas, aprendizaje basado en correcciones y explicación conversacional puede ofrecer confianza sin exponer datos financieros crudos a un LLM.

## 3. Objetivos

### 3.1 Objetivos funcionales

- Importar movimientos desde archivos CSV y Excel de distintos bancos.
- Recordar el mapeo de columnas para cada cuenta o formato.
- Detectar duplicados exactos y posibles duplicados.
- Clasificar movimientos con confianza explícita y revisión de excepciones.
- Gestionar un presupuesto mensual total y límites por categoría.
- Detectar suscripciones, variaciones de precio y posibles servicios olvidados.
- Explicar variaciones del presupuesto y señalar sus movimientos causales.
- Crear acciones pendientes sin ejecutar operaciones financieras.
- Permitir consultas en lenguaje natural sobre información anonimizada.

### 3.2 Objetivos de calidad del producto

- Mantener trazabilidad entre el movimiento original, su clasificación y cualquier corrección.
- Mantener los datos bancarios originales en el equipo del usuario.
- Separar resultados calculados de explicaciones generadas por el LLM.
- Permitir utilizar el análisis básico aunque el proveedor LLM no esté disponible.
- Informar siempre la fecha de la última importación.

### 3.3 Objetivos de negocio y validación

- Reducir el tiempo activo dedicado a cada revisión de gastos.
- Identificar oportunidades confirmadas de ahorro.
- Ayudar al usuario a mantenerse dentro de su presupuesto mensual general.
- Validar que el usuario comprenda y confíe en las explicaciones y clasificaciones.

### 3.4 Definición de éxito

| Indicador | Definición del piloto |
|---|---|
| Cumplimiento del presupuesto | El gasto total del mes es igual o inferior al presupuesto mensual general. |
| Ahorro potencial recurrente | Suma mensual de suscripciones que el usuario confirma que desea revisar o dejar de usar; se muestra también anualizada. |
| Ahorro potencial puntual | Suma de cobros duplicados confirmados; se muestra separada y no se anualiza. |
| Tiempo ahorrado estimado | Diferencia entre el tiempo habitual declarado por el usuario y el tiempo activo de una revisión finalizada. |
| Calidad de clasificación | Porcentaje de movimientos clasificados automáticamente que el usuario no corrige. |

## 4. No objetivos y fuera de alcance

El piloto no incluirá:

- Conexiones directas con bancos.
- Sincronización automática o en tiempo real.
- Ejecución de pagos, transferencias o cancelaciones automáticas.
- Más de un usuario o finanzas familiares compartidas.
- Autenticación propia de la aplicación.
- Cifrado adicional administrado por la aplicación.
- Varias monedas o conversión de divisas.
- Compras en cuotas o proyección de cuotas futuras.
- Detección y vinculación de devoluciones o reversas.
- Inversiones, impuestos, créditos o asesoría financiera regulada.
- Exportación de movimientos o informes.
- Eliminación de lotes, restauración o borrado total desde la interfaz.
- Notificaciones por correo o sistema operativo.
- Procesos en segundo plano cuando la aplicación está cerrada.
- Aplicación móvil nativa.
- Historial conversacional persistente entre sesiones.

Los detalles de arquitectura, stack, persistencia física, empaquetado y adaptadores de proveedor se definirán en un diseño técnico separado.

## 5. Usuarios objetivo

### 5.1 Persona principal

**Usuario individual que administra sus gastos personales.** Tiene conocimientos financieros básicos, utiliza banca en línea y puede descargar un estado de movimientos, pero no necesariamente domina hojas de cálculo ni conceptos técnicos.

### 5.2 Necesidades

- Consolidar movimientos de cuentas y tarjetas.
- Entender rápidamente en qué se gastó el dinero.
- Revisar solo los movimientos que requieren atención.
- Detectar gastos recurrentes y aumentos.
- Saber si el presupuesto mensual está en riesgo.
- Recibir explicaciones simples y verificables.

### 5.3 Jobs-to-be-done

- Cuando descargo movimientos bancarios, quiero incorporarlos sin reordenar manualmente el archivo.
- Cuando reviso mis gastos, quiero concentrarme en excepciones y no reclasificar lo conocido.
- Cuando el gasto cambia, quiero saber qué categorías y movimientos explican la diferencia.
- Cuando pago servicios recurrentes, quiero detectar aumentos y decidir si todavía los necesito.
- Cuando consulto al asistente, quiero recibir respuestas basadas en mis datos sin revelar información bancaria identificable.

### 5.4 Casos de uso principales

1. Configurar la aplicación y el presupuesto inicial.
2. Crear una cuenta y mapear un archivo bancario.
3. Importar movimientos semanales.
4. Revisar movimientos inciertos y posibles duplicados.
5. Confirmar transferencias internas y pagos de tarjetas.
6. Revisar presupuesto, alertas y explicaciones.
7. Confirmar y administrar suscripciones.
8. Gestionar acciones sugeridas.
9. Consultar al asistente.

## 6. Alcance del MVP

### 6.1 Funcionalidades incluidas

- Configuración inicial de moneda, presupuesto y tiempo habitual de revisión.
- Registro lógico de cuentas de origen.
- Importación CSV/XLSX con mapeo de columnas reutilizable.
- Validación previa y vista de muestra.
- Copia de seguridad automática antes de cada importación; solo se conserva la última.
- Clasificación de gastos e ingresos.
- Reglas personales y aprendizaje desde correcciones.
- Detección de duplicados y transferencias internas.
- Presupuesto total y límites por categoría.
- Dashboard mensual.
- Detección y confirmación de suscripciones.
- Alertas de aumentos y posible falta de uso.
- Bandeja de acciones sugeridas.
- Asistente conversacional con contexto anonimizado.
- Aviso interno cuando los datos tienen siete días o más de antigüedad.

### 6.2 Supuestos explícitos

- A-001: El usuario puede obtener un archivo CSV o XLSX de cada institución.
- A-002: Cada fila representa un movimiento contabilizado y contiene fecha, descripción y monto, o columnas separadas de débito y crédito.
- A-003: El usuario asignará un nombre a cada cuenta de origen.
- A-004: Todos los movimientos del piloto utilizan CLP.
- A-005: El mes presupuestario coincide con el mes calendario.
- A-006: El usuario revisará la aplicación al menos semanalmente.
- A-007: El historial de chat existe solo durante la sesión activa.
- A-008: La seguridad de acceso depende de la sesión y permisos del sistema operativo.
- A-009: Las explicaciones del LLM son informativas y no reemplazan los cálculos del producto.

### 6.3 Dependencias de producto

- Disponibilidad de archivos bancarios legibles.
- Clave y endpoint válidos para usar el asistente LLM.
- Capacidad del proveedor para aceptar un contrato de API compatible con el formato de OpenAI.
- Participación del usuario para confirmar categorías, duplicados, transferencias y suscripciones dudosas.

## 7. Flujos de usuario

### 7.1 Configuración inicial

1. El usuario selecciona `es-CL` y CLP, preconfigurados por defecto.
2. Declara cuánto tiempo tarda normalmente en revisar sus gastos.
3. Define el presupuesto mensual general.
4. Revisa categorías iniciales y define límites opcionales por categoría.
5. Configura el proveedor y modelo del asistente o continúa sin asistente.
6. Llega al estado vacío del dashboard.

### 7.2 Primera importación

1. El usuario crea o selecciona una cuenta de origen.
2. Selecciona un archivo CSV o XLSX.
3. El sistema valida el tipo, estructura y posibilidad de lectura.
4. El usuario mapea fecha, descripción, monto o débito/crédito y campos opcionales.
5. El sistema muestra una vista previa y errores por fila.
6. El usuario confirma la importación.
7. El sistema crea la copia de seguridad previa, normaliza y analiza movimientos.
8. Se presenta un resumen: importados, excluidos, rechazados y pendientes de revisión.

### 7.3 Importación con formato recordado

1. El usuario selecciona la cuenta y el archivo.
2. El sistema propone el mapeo recordado.
3. Si las columnas coinciden, el usuario revisa la muestra y confirma.
4. Si cambió el formato, el sistema solicita corregir el mapeo sin sobrescribirlo hasta una importación exitosa.

### 7.4 Revisión de excepciones

1. El usuario abre la bandeja de revisión.
2. Revisa movimientos con confianza inferior a 85%, posibles duplicados y transferencias candidatas.
3. Confirma o corrige la decisión.
4. Puede crear una regla para movimientos futuros.
5. Finaliza la revisión o pospone elementos.

### 7.5 Revisión del presupuesto

1. El dashboard muestra gasto total, presupuesto disponible, porcentaje consumido y fecha de datos.
2. Muestra alertas de 80%, 100% o proyección de exceso.
3. El usuario abre una variación para ver categorías y movimientos responsables.
4. Puede convertir una recomendación en acción pendiente.

### 7.6 Suscripciones

1. El sistema detecta un patrón recurrente candidato.
2. El usuario confirma o descarta que sea una suscripción.
3. Para suscripciones confirmadas, el sistema detecta aumentos.
4. Periódicamente pregunta si el servicio continúa en uso.
5. Si el usuario indica que no, crea una oportunidad de ahorro y una acción; no cancela el servicio.

### 7.7 Conversación

1. El usuario formula una pregunta.
2. El sistema determina si puede responder con datos calculados disponibles.
3. Construye un contexto mínimo y anonimizado.
4. El asistente responde distinguiendo cifras calculadas de interpretación.
5. Si el proveedor falla, se informa el error y el resto de la aplicación continúa operativo.

### 7.8 Estados vacíos

- Sin importaciones: explicar que se necesita crear una cuenta e importar un archivo.
- Sin presupuesto: permitir analizar movimientos, pero solicitar definir presupuesto para activar alertas.
- Sin movimientos pendientes: indicar que la revisión está al día.
- Sin suscripciones: explicar que se necesitan al menos tres cobros compatibles para proponer una.
- Sin proveedor LLM: mantener dashboard y cálculos; deshabilitar conversación con una acción de configuración.

### 7.9 Errores y casos límite

- Archivo vacío, protegido, corrupto o con formato no soportado.
- Columnas obligatorias ausentes o valores de fecha/monto ilegibles.
- Mezcla de separadores decimales o signos inconsistentes.
- Archivo parcialmente válido: importar solo tras mostrar el impacto y recibir confirmación.
- Reimportación completa o parcial del mismo archivo.
- Movimientos futuros o extremadamente antiguos.
- Dos cuentas con nombres iguales.
- Cargos recurrentes con fechas variables.
- Proveedor LLM sin disponibilidad, credenciales inválidas o respuesta no válida.
- Datos desactualizados que hacen poco confiable una proyección.

## 8. Pantallas y módulos

| Módulo | Propósito | Componentes y datos | Acciones | Estados y validaciones |
|---|---|---|---|---|
| Configuración inicial | Preparar el piloto | Región, moneda, línea base de tiempo, presupuesto, categorías | Guardar y continuar | Campos obligatorios, valores positivos, estado incompleto |
| Dashboard | Resumir el mes | Gasto, presupuesto, disponible, proyección, ingresos, categorías, alertas, ahorro potencial, fecha de datos | Cambiar mes, abrir detalle, iniciar importación, preguntar al asistente | Sin datos, datos desactualizados, carga, error parcial |
| Cuentas y formatos | Administrar fuentes | Nombre de cuenta, tipo, mapeos recordados, última importación | Crear cuenta, editar nombre, crear/actualizar mapeo | Nombre duplicado, mapeo incompatible |
| Importación | Incorporar movimientos | Archivo, cuenta, columnas, muestra, resumen de validación | Seleccionar, mapear, validar, confirmar | Archivo inválido, filas rechazadas, cambio de formato, fallo de respaldo |
| Bandeja de revisión | Resolver excepciones | Movimiento, fecha, monto, descripción local, propuesta, confianza, motivo | Confirmar, corregir, crear regla, posponer | Sin pendientes, posible duplicado, transferencia candidata |
| Movimientos | Consultar historial | Fecha, cuenta, descripción, monto, tipo, categoría, confianza, lote | Buscar, filtrar, editar categoría | Sin resultados, filtros inválidos |
| Presupuestos | Definir límites | Mes, límite total, límites por categoría, consumo | Copiar mes anterior, editar límites | Valores negativos, categoría sin límite, mes sin presupuesto |
| Categorías y reglas | Personalizar clasificación | Categorías, alias, palabras clave, reglas y prioridad | Crear, editar, combinar, desactivar regla | Conflicto entre reglas, categoría en uso |
| Suscripciones | Gestionar recurrencias | Comercio normalizado local, cadencia, monto esperado, último cobro, estado | Confirmar, descartar, marcar uso, crear acción | Candidato insuficiente, aumento detectado, sin candidatos |
| Acciones | Dar seguimiento | Tipo, motivo, ahorro potencial, estado y fecha | Resolver, descartar, posponer | Sin acciones, fecha de posposición inválida |
| Asistente | Explicar y consultar | Conversación de sesión, fecha de datos, aviso de alcance | Preguntar, usar pregunta sugerida, crear acción desde recomendación | Sin proveedor, timeout, respuesta inválida, datos insuficientes |
| Ajustes | Cambiar preferencias | Umbrales, proveedor/modelo, presupuesto por defecto, región | Validar conexión, guardar cambios | Credenciales inválidas, endpoint incompatible, valores fuera de rango |

## 9. Requisitos funcionales en formato EARS

### 9.1 Configuración

- **FR-001** — CUANDO el usuario abre la aplicación por primera vez, EL SISTEMA DEBERÁ guiarlo para configurar región, moneda, presupuesto mensual y tiempo habitual de revisión.
- **FR-002** — DONDE se utilice la configuración inicial del piloto, EL SISTEMA DEBERÁ proponer `es-CL`, CLP y fechas `DD-MM-AAAA`.
- **FR-003** — CUANDO el usuario configure un presupuesto, EL SISTEMA DEBERÁ aceptar un límite mensual general y límites opcionales por categoría.
- **FR-004** — CUANDO comience un nuevo mes, EL SISTEMA DEBERÁ permitir copiar los límites del mes anterior sin trasladar saldos ni excesos.

### 9.2 Cuentas, formatos e importación

- **FR-005** — CUANDO el usuario registre una fuente bancaria, EL SISTEMA DEBERÁ solicitar un nombre único para la cuenta.
- **FR-006** — CUANDO el usuario seleccione un archivo, EL SISTEMA DEBERÁ aceptar únicamente CSV o XLSX y validar que pueda leerse antes de procesarlo.
- **FR-007** — CUANDO no exista un mapeo compatible, EL SISTEMA DEBERÁ permitir asociar columnas de origen con fecha, descripción y monto, o con débito y crédito separados.
- **FR-008** — CUANDO un mapeo produzca una muestra válida, EL SISTEMA DEBERÁ permitir guardarlo para la cuenta y reutilizarlo.
- **FR-009** — SI el formato recordado no coincide con las columnas actuales, ENTONCES EL SISTEMA DEBERÁ solicitar un nuevo mapeo y conservar el anterior hasta completar una importación válida.
- **FR-010** — CUANDO el usuario solicite importar, EL SISTEMA DEBERÁ mostrar una vista previa y un conteo de filas válidas, inválidas y potencialmente duplicadas.
- **FR-011** — CUANDO el usuario confirme una importación, EL SISTEMA DEBERÁ crear una copia de seguridad previa antes de modificar los datos.
- **FR-012** — SI no puede crearse la copia de seguridad, ENTONCES EL SISTEMA DEBERÁ cancelar la importación sin modificar datos.
- **FR-013** — CUANDO finalice una importación, EL SISTEMA DEBERÁ mostrar cantidades importadas, excluidas, rechazadas y pendientes de revisión.
- **FR-014** — SI una fila no contiene fecha o monto interpretable, ENTONCES EL SISTEMA DEBERÁ rechazarla e informar la fila y el motivo.

### 9.3 Movimientos y clasificación

- **FR-015** — CUANDO se procese un movimiento, EL SISTEMA DEBERÁ conservar su cuenta, fecha, descripción original local, monto, tipo, lote y decisión de clasificación.
- **FR-016** — CUANDO un movimiento tenga confianza igual o superior a 85%, EL SISTEMA DEBERÁ clasificarlo automáticamente.
- **FR-017** — CUANDO un movimiento tenga confianza inferior a 85%, EL SISTEMA DEBERÁ enviarlo a la bandeja de revisión.
- **FR-018** — DONDE exista una regla explícita del usuario, EL SISTEMA DEBERÁ aplicarla antes que cualquier inferencia y asignarle confianza de 100%.
- **FR-019** — CUANDO el usuario corrija una categoría, EL SISTEMA DEBERÁ conservar la corrección y ofrecer crear una regla para movimientos futuros.
- **FR-020** — CUANDO el usuario combine categorías, EL SISTEMA DEBERÁ reasignar los movimientos y límites asociados a la categoría de destino después de mostrar el impacto.

### 9.4 Duplicados y transferencias

- **FR-021** — CUANDO dos movimientos compartan cuenta, fecha, monto y descripción normalizada, EL SISTEMA DEBERÁ tratar el segundo como duplicado exacto y excluirlo automáticamente.
- **FR-022** — CUANDO dos movimientos compartan monto y comercio normalizado dentro de dos días, EL SISTEMA DEBERÁ presentarlos como posible duplicado para confirmación.
- **FR-023** — CUANDO se identifiquen montos opuestos en cuentas propias dentro de tres días, EL SISTEMA DEBERÁ proponerlos como transferencia interna.
- **FR-024** — CUANDO el usuario confirme una transferencia interna, EL SISTEMA DEBERÁ excluir ambos movimientos de ingresos y gastos.
- **FR-025** — DONDE una transferencia corresponda al pago de una tarjeta registrada, EL SISTEMA DEBERÁ aplicar el mismo tratamiento de transferencia interna.

### 9.5 Presupuesto e ingresos

- **FR-026** — CUANDO se muestre el presupuesto mensual, EL SISTEMA DEBERÁ calcular consumo, disponible y porcentaje usando solo gastos válidos del mes.
- **FR-027** — DONDE un movimiento sea ingreso, EL SISTEMA DEBERÁ mostrarlo en el flujo mensual y excluirlo del consumo del presupuesto.
- **FR-028** — CUANDO el gasto alcance 80% del presupuesto general o de una categoría, EL SISTEMA DEBERÁ generar una alerta preventiva.
- **FR-029** — CUANDO el gasto alcance o supere 100% del presupuesto general o de una categoría, EL SISTEMA DEBERÁ generar una alerta de exceso.
- **FR-030** — CUANDO exista información suficiente y la proyección lineal supere el límite, EL SISTEMA DEBERÁ generar una alerta de exceso proyectado.
- **FR-031** — DONDE se muestre una alerta o proyección, EL SISTEMA DEBERÁ indicar la fecha de la última importación.
- **FR-032** — CUANDO hayan pasado siete días desde la última importación, EL SISTEMA DEBERÁ mostrar un aviso interno de datos desactualizados.

### 9.6 Suscripciones y ahorro

- **FR-033** — CUANDO existan al menos tres cobros compatibles del mismo comercio, EL SISTEMA DEBERÁ evaluar si forman una recurrencia semanal, mensual, trimestral o anual.
- **FR-034** — CUANDO se detecte una recurrencia candidata, EL SISTEMA DEBERÁ solicitar confirmación antes de registrarla como suscripción.
- **FR-035** — CUANDO una suscripción confirmada aumente más de 5% y al menos CLP 500, EL SISTEMA DEBERÁ generar una alerta de aumento.
- **FR-036** — CUANDO una suscripción permanezca activa, EL SISTEMA DEBERÁ solicitar periódicamente al usuario confirmar si todavía utiliza el servicio.
- **FR-037** — CUANDO el usuario indique que ya no utiliza una suscripción, EL SISTEMA DEBERÁ crear una oportunidad de ahorro y una acción pendiente sin cancelar el servicio.
- **FR-038** — CUANDO el usuario confirme un cobro duplicado, EL SISTEMA DEBERÁ registrarlo como oportunidad de ahorro puntual.
- **FR-039** — DONDE se muestre ahorro potencial, EL SISTEMA DEBERÁ separar ahorro recurrente mensual/anual de ahorro puntual y no presentarlo como ahorro realizado.

### 9.7 Variaciones y acciones

- **FR-040** — CUANDO el usuario compare dos meses, EL SISTEMA DEBERÁ mostrar la variación total, las categorías responsables y los movimientos con mayor contribución.
- **FR-041** — CUANDO el sistema genere una recomendación accionable, EL SISTEMA DEBERÁ permitir crear una acción pendiente.
- **FR-042** — CUANDO el usuario gestione una acción, EL SISTEMA DEBERÁ permitir marcarla como resuelta, descartada o pospuesta.
- **FR-043** — EL SISTEMA NO DEBERÁ ejecutar pagos, transferencias, cancelaciones ni comunicaciones a proveedores.

### 9.8 Asistente

- **FR-044** — CUANDO el usuario formule una pregunta dentro del alcance, EL SISTEMA DEBERÁ responder utilizando resultados calculados y contexto anonimizado.
- **FR-045** — CUANDO prepare una solicitud al LLM, EL SISTEMA DEBERÁ excluir archivos, descripciones bancarias originales, nombres de cuentas y nombres reales de comercios.
- **FR-046** — DONDE sea necesario referirse a un comercio o suscripción, EL SISTEMA DEBERÁ utilizar un identificador anónimo estable dentro de la solicitud.
- **FR-047** — CUANDO una respuesta incluya cifras, EL SISTEMA DEBERÁ distinguir las cifras calculadas de la interpretación generada.
- **FR-048** — SI el proveedor LLM no responde o rechaza la solicitud, ENTONCES EL SISTEMA DEBERÁ informar el problema sin afectar importaciones, presupuestos ni análisis.
- **FR-049** — SI el usuario solicita asesoría de inversión, crédito, impuestos o una acción financiera regulada, ENTONCES EL SISTEMA DEBERÁ explicar el límite y no proporcionar una recomendación personalizada.
- **FR-050** — CUANDO termine la sesión de la aplicación, EL SISTEMA DEBERÁ descartar el historial conversacional del MVP.

### 9.9 Métricas

- **FR-051** — CUANDO el usuario finalice explícitamente una revisión, EL SISTEMA DEBERÁ calcular su duración activa y compararla con la línea base declarada.
- **FR-052** — SI una revisión no se finaliza explícitamente, ENTONCES EL SISTEMA NO DEBERÁ incluirla en la estimación de tiempo ahorrado.
- **FR-053** — CUANDO cierre un mes, EL SISTEMA DEBERÁ indicar si el gasto total cumplió el presupuesto general.
- **FR-054** — DONDE existan límites por categoría, EL SISTEMA DEBERÁ mostrarlos y alertarlos sin utilizarlos para el KPI general de cumplimiento.

## 10. Requisitos no funcionales

### 10.1 Rendimiento

Los siguientes valores son objetivos propuestos para validar en el piloto; el diseño técnico deberá definir el equipo de referencia y confirmar su viabilidad.

- **NFR-001:** Una importación de hasta 50.000 filas deberá completar validación y análisis en menos de 15 segundos en el equipo de referencia que defina el diseño técnico.
- **NFR-002:** Las vistas de dashboard y movimientos deberán responder en menos de 2 segundos para un historial de hasta 250.000 movimientos.
- **NFR-003:** La interfaz deberá mostrar progreso cuando una operación tarde más de 500 ms.

### 10.2 Seguridad y privacidad

- **NFR-004:** Los datos bancarios originales deberán permanecer en el equipo del usuario.
- **NFR-005:** Ningún secreto, clave API o descripción bancaria original deberá aparecer en mensajes de error o registros visibles.
- **NFR-006:** La aplicación deberá depender de la sesión y permisos del sistema operativo para controlar acceso durante el piloto.
- **NFR-007:** Toda solicitud al LLM deberá aplicar minimización y anonimización antes de abandonar el equipo.
- **NFR-008:** La interfaz deberá advertir que el MVP no agrega cifrado ni autenticación propios.

### 10.3 Usabilidad y accesibilidad

- **NFR-009:** Un usuario no técnico deberá completar su primera importación siguiendo instrucciones en pantalla, sin editar el archivo de origen.
- **NFR-010:** Los estados de confianza, alertas y errores no deberán depender exclusivamente del color.
- **NFR-011:** Todas las decisiones automáticas relevantes deberán mostrar una explicación breve de la regla aplicada.
- **NFR-012:** La interfaz deberá ser navegable mediante teclado en los flujos principales.

### 10.4 Compatibilidad y disponibilidad

- **NFR-013:** El producto deberá ser utilizable localmente en Windows, macOS y Linux mediante navegadores modernos.
- **NFR-014:** Importación, clasificación, presupuesto y dashboard deberán funcionar aunque el proveedor LLM esté indisponible.
- **NFR-015:** Las funciones conversacionales podrán estar indisponibles cuando falle la API externa, sin degradar los datos locales.

### 10.5 Mantenibilidad y observabilidad funcional

- **NFR-016:** Las reglas de negocio y umbrales deberán estar identificados, versionados y cubiertos por pruebas determinísticas.
- **NFR-017:** Cada importación deberá producir un resumen trazable con lote, fecha, resultado y errores por fila.
- **NFR-018:** Cada clasificación deberá conservar su origen: regla del usuario, aprendizaje por corrección, diccionario o revisión manual.
- **NFR-019:** Los cambios de proveedor LLM no deberán alterar resultados financieros ya calculados.

### 10.6 Escalabilidad del piloto

- **NFR-020:** El piloto se optimizará para un usuario y una instalación local; multiusuario y sincronización no son requisitos.

## 11. Modelo de datos conceptual

| Entidad | Campos relevantes | Relaciones y validaciones |
|---|---|---|
| UserSettings | locale, currency, review_baseline_minutes, classification_threshold, alert thresholds | Una configuración activa; CLP y `es-CL` por defecto |
| Account | id, name, account_type, active | Nombre único; contiene movimientos y mapeos |
| ImportProfile | id, account_id, format_signature, column_mapping, date_format, amount_mode | Pertenece a una cuenta; requiere fecha, descripción y monto o débito/crédito |
| ImportBatch | id, account_id, filename, imported_at, row_counts, status | Agrupa movimientos y errores de una importación |
| Transaction | id, batch_id, account_id, date, original_description, normalized_merchant, amount, direction, category_id, confidence, classification_source, status | Monto no nulo; dirección `expense`, `income` o `transfer`; descripción original solo local |
| Category | id, name, active, merged_into | Nombre único entre categorías activas |
| ClassificationRule | id, priority, match_type, match_value, category_id, active | Reglas explícitas prevalecen sobre inferencias |
| Budget | id, month, total_limit | Un presupuesto total por mes; valor no negativo |
| CategoryBudget | budget_id, category_id, limit | Un límite por categoría y mes; valor no negativo |
| DuplicateCandidate | id, transaction_a, transaction_b, match_type, status | Estado `pending`, `confirmed`, `dismissed` |
| TransferCandidate | id, debit_transaction, credit_transaction, status | Movimientos de cuentas distintas, montos opuestos |
| Subscription | id, merchant_key, cadence, expected_amount, status, last_reviewed_at | Requiere confirmación; comercio real permanece local |
| Alert | id, type, severity, period, related_entity, status, created_at | Tipos: presupuesto, proyección, aumento, datos desactualizados |
| ActionItem | id, type, title, reason, potential_saving_type, potential_saving_amount, status, snoozed_until | Estado `pending`, `resolved`, `dismissed`, `snoozed` |
| ReviewSession | id, started_at, completed_at, active_minutes, completed | Solo sesiones finalizadas alimentan la métrica |

Ejemplo conceptual de un movimiento:

```json
{
  "id": "txn_01",
  "account_id": "account_credit_card",
  "import_batch_id": "batch_2026_07_14",
  "date": "2026-07-10",
  "original_description": "DESCRIPCION CONSERVADA SOLO LOCALMENTE",
  "normalized_merchant": "merchant_local_12",
  "amount_clp": 15990,
  "direction": "expense",
  "category_id": "subscriptions",
  "classification_confidence": 0.95,
  "classification_source": "confirmed_merchant_history",
  "status": "active"
}
```

## 12. Integraciones de producto

### 12.1 Archivos bancarios

- Entrada manual CSV y XLSX.
- Sin API bancaria ni autenticación bancaria.
- Campos mínimos: fecha, descripción y monto, o fecha, descripción, débito y crédito.
- Errores deben reportarse por fila sin modificar el archivo original.

### 12.2 Proveedor LLM

- OpenAI será la configuración inicial del piloto.
- El usuario podrá configurar otro proveedor remoto mediante nombre, URL base, clave API e identificador de modelo.
- El proveedor alternativo deberá ofrecer un contrato compatible con el formato de API de OpenAI definido en el diseño técnico.
- Solo se enviarán datos anonimizados y mínimos.
- La aplicación deberá manejar credenciales inválidas, límite de solicitudes, timeout, indisponibilidad y respuesta no interpretable.
- Los modelos locales quedan fuera de alcance.

Los detalles de autenticación de API, almacenamiento de credenciales, reintentos y límites técnicos se definirán en el diseño técnico.

## 13. Reglas de negocio

### 13.1 Cálculos base

```text
Gasto mensual = suma de movimientos expense válidos del mes
                - duplicados confirmados/excluidos
                - transferencias internas confirmadas

Consumo de presupuesto (%) = gasto mensual / presupuesto mensual * 100

Disponible = presupuesto mensual - gasto mensual
```

Los ingresos se muestran en el flujo mensual, pero no compensan el consumo del presupuesto.

### 13.2 Proyección

```text
Proyección lineal = gasto acumulado / días transcurridos * días del mes
```

La proyección solo se mostrará cuando hayan transcurrido al menos siete días del mes y la última importación no tenga más de siete días. Si no cumple ambas condiciones, se mostrará “datos insuficientes o desactualizados”.

### 13.3 Clasificación

Categorías iniciales editables:

- Vivienda.
- Alimentación.
- Transporte.
- Salud.
- Servicios básicos.
- Suscripciones.
- Educación.
- Entretención.
- Compras personales.
- Seguros.
- Comisiones y gastos financieros.
- Mascotas.
- Viajes.
- Regalos y donaciones.
- Otros.

Los ingresos y las transferencias internas son tipos de movimiento y no categorías de gasto.

Prioridad de decisión:

1. Regla explícita del usuario: confianza 1,00.
2. Comercio corregido al menos dos veces hacia la misma categoría: confianza 0,95.
3. Comercio corregido una vez: confianza 0,90.
4. Coincidencia con diccionario validado: confianza 0,85.
5. Sin coincidencia suficiente: revisión manual.

El umbral predeterminado de clasificación automática es 0,85 y será configurable.

### 13.4 Duplicados

- Exacto: misma cuenta, fecha, monto y descripción normalizada. Se excluye automáticamente.
- Posible: mismo monto y comercio normalizado dentro de dos días. Requiere confirmación.
- Una confirmación de duplicado puede generar ahorro puntual; un candidato no confirmado no cuenta como ahorro.

### 13.5 Transferencias internas

- Candidato: montos opuestos de igual valor, en cuentas distintas, dentro de tres días.
- Siempre requiere confirmación.
- Una transferencia confirmada queda fuera de ingresos y gastos.
- Los pagos de tarjetas registradas utilizan esta misma regla.

### 13.6 Presupuestos

- Período: mes calendario.
- Sin rollover de saldo o exceso.
- Alertas al 80%, 100% y proyección de exceso.
- El KPI de cumplimiento considera solo el presupuesto general.
- Los límites por categoría generan alertas, pero no afectan el KPI general.

### 13.7 Suscripciones

Una recurrencia candidata requiere al menos tres cobros del mismo comercio normalizado y una de estas ventanas:

| Cadencia | Intervalo predeterminado entre cobros |
|---|---|
| Semanal | 5 a 9 días |
| Mensual | 25 a 35 días |
| Trimestral | 80 a 100 días |
| Anual | 350 a 380 días |

El monto podrá variar hasta 10% durante la detección inicial. El usuario deberá confirmar la suscripción.

El sistema solicitará reconfirmar el uso de una suscripción cada 90 días. El usuario podrá posponer la revisión.

Se genera alerta de aumento cuando se cumplen ambas condiciones:

```text
nuevo monto > monto esperado * 1,05
Y
nuevo monto - monto esperado >= CLP 500
```

### 13.8 Ahorro potencial

- Recurrente: solo suscripciones confirmadas que el usuario indique que ya no utiliza. Se muestra mensual y anualizada (`mensual * 12`).
- Puntual: cobro duplicado confirmado. Se muestra una sola vez y no se anualiza.
- Ninguna oportunidad se presenta como ahorro realizado.

### 13.9 Variación mensual

```text
Variación total = gasto del mes actual - gasto del período comparado
Contribución de categoría = gasto categoría actual - gasto categoría comparada
```

El sistema ordenará categorías y movimientos por contribución absoluta a la variación y mostrará primero los de mayor impacto.

## 14. Restricciones para el diseño técnico posterior

Esta especificación no selecciona ni prescribe arquitectura de implementación. El diseño técnico deberá demostrar cómo satisface estas restricciones de producto:

- Ejecución local y multiplataforma, con validación inicial en Windows.
- Datos financieros originales almacenados y procesados localmente.
- Separación entre cálculos determinísticos y explicaciones del LLM.
- Capacidad de cambiar entre APIs compatibles sin alterar reglas financieras.
- Operación del núcleo funcional cuando el LLM no esté disponible.
- Respaldo previo a importación conservando únicamente la última copia.
- Trazabilidad y pruebas de las reglas FR y BR.

Las decisiones sobre stack, componentes, persistencia física, credenciales, empaquetado, procesos y contratos internos pertenecen al documento de diseño técnico.

## 15. Criterios de aceptación

### AC-01 — Primera importación

- **Dado que** el usuario tiene una cuenta sin formato configurado,
- **Cuando** selecciona un CSV válido, mapea los campos obligatorios y confirma,
- **Entonces** el sistema crea el respaldo, importa las filas válidas y muestra el resumen de resultados.

### AC-02 — Formato recordado

- **Dado que** existe un mapeo exitoso para una cuenta,
- **Cuando** el usuario carga otro archivo compatible,
- **Entonces** el sistema propone el mapeo y permite confirmar sin configurarlo nuevamente.

### AC-03 — Archivo inválido

- **Dado que** el archivo está vacío, corrupto o no contiene campos obligatorios,
- **Cuando** el usuario intenta validarlo,
- **Entonces** el sistema bloquea la importación, explica el motivo y no modifica datos.

### AC-04 — Duplicado exacto

- **Dado que** un movimiento ya existe con misma cuenta, fecha, monto y descripción normalizada,
- **Cuando** vuelve a aparecer en una importación,
- **Entonces** el sistema lo excluye y lo incluye en el conteo de duplicados exactos.

### AC-05 — Clasificación incierta

- **Dado que** un movimiento tiene confianza inferior a 85%,
- **Cuando** termina la importación,
- **Entonces** el movimiento aparece en revisión y no se presenta como clasificación confirmada.

### AC-06 — Aprendizaje por corrección

- **Dado que** el usuario corrige un comercio y crea una regla,
- **Cuando** se importa un movimiento futuro que coincide,
- **Entonces** el sistema aplica la regla con prioridad y confianza de 100%.

### AC-07 — Transferencia interna

- **Dado que** existen movimientos opuestos en cuentas propias dentro de tres días,
- **Cuando** el usuario confirma la transferencia,
- **Entonces** ninguno afecta ingresos ni presupuesto.

### AC-08 — Alerta de presupuesto

- **Dado que** existe un presupuesto mensual,
- **Cuando** el gasto válido alcanza 80% o 100%,
- **Entonces** el sistema genera la alerta correspondiente e indica la fecha de los datos.

### AC-09 — Suscripción

- **Dado que** existen tres cobros con cadencia compatible,
- **Cuando** el usuario confirma el patrón,
- **Entonces** el sistema registra la suscripción y comienza a evaluar aumentos.

### AC-10 — Aumento de suscripción

- **Dado que** una suscripción tiene monto esperado,
- **Cuando** un nuevo cobro supera 5% y CLP 500 simultáneamente,
- **Entonces** el sistema genera una alerta mostrando monto anterior, nuevo monto y diferencia.

### AC-11 — Datos anonimizados

- **Dado que** el usuario formula una consulta,
- **Cuando** se construye la solicitud externa,
- **Entonces** no contiene archivo, descripción original, cuenta ni comercio real.

### AC-12 — Fallo del LLM

- **Dado que** el proveedor LLM no está disponible,
- **Cuando** el usuario abre el dashboard o importa movimientos,
- **Entonces** las funciones determinísticas continúan disponibles y solo el asistente informa indisponibilidad.

### AC-13 — Ahorro potencial

- **Dado que** existe una suscripción candidata o posible duplicado,
- **Cuando** todavía no fue confirmado por el usuario,
- **Entonces** su monto no se incluye en ahorro potencial.

### AC-14 — Revisión y tiempo ahorrado

- **Dado que** el usuario inició una revisión,
- **Cuando** la finaliza explícitamente,
- **Entonces** el sistema compara su duración activa con la línea base y etiqueta el resultado como estimación.

## 16. Riesgos y mitigaciones

| Riesgo | Tipo | Impacto | Mitigación |
|---|---|---|---|
| Formatos bancarios inconsistentes | Producto/datos | Importaciones fallidas o montos incorrectos | Vista previa, mapeo explícito, validación por fila y resumen antes de confirmar |
| Duplicados no detectados | Datos | Presupuesto inflado | Dos niveles de detección, cuenta de origen y pruebas con reimportaciones parciales |
| Falsos positivos de suscripción | Producto | Alertas molestas o ahorro exagerado | Tres cobros mínimos y confirmación del usuario |
| Clasificación incorrecta | Producto | Pérdida de confianza | Confianza visible, revisión bajo 85%, reglas del usuario y trazabilidad |
| Datos desactualizados | Producto | Proyecciones engañosas | Fecha visible, aviso a siete días y supresión de proyección desactualizada |
| Exposición a un LLM | Privacidad | Revelación de información financiera | Minimización, anonimización y exclusión de campos identificables |
| Proveedor LLM inestable | Dependencia | Asistente indisponible | Núcleo funcional independiente y error aislado |
| Sin cifrado o autenticación propios | Seguridad | Otro usuario del equipo podría acceder | Advertencia visible, dependencia explícita de seguridad del SO; cifrado futuro |
| Solo una copia de seguridad | Operación | Recuperación limitada | Crear respaldo antes de cada importación, cancelar si falla y documentar limitación |
| Sin borrado desde la interfaz | Privacidad/producto | Menor control del usuario | Declararlo como limitación del piloto y priorizarlo para 1.1 |
| Interpretación como asesoría | Legal/compliance | Decisiones financieras inapropiadas | Alcance limitado, lenguaje informativo, disclaimer y rechazo de temas regulados |
| Métricas de ahorro exageradas | Producto | Pérdida de credibilidad | Requerir confirmación, separar recurrente/puntual y no afirmar ahorro realizado |

## 17. Roadmap

### MVP / piloto

- Importación CSV/XLSX y formatos recordados.
- Clasificación, revisión, categorías y reglas.
- Duplicados, transferencias internas y pagos de tarjetas.
- Presupuesto, alertas y variaciones.
- Suscripciones y ahorro potencial.
- Acciones pendientes.
- Dashboard y asistente con anonimización.
- Métricas de éxito del piloto.

### Versión 1.1

- Eliminación de lotes y borrado total desde la interfaz.
- Restauración guiada del último respaldo.
- Exportación CSV e informes.
- Tratamiento de devoluciones y reversas.
- Historial conversacional opcional y controlado por el usuario.
- Cifrado local y protección adicional opcional.
- Mejoras de accesibilidad y formatos bancarios frecuentes.

### Futuro

- Conexiones bancarias mediante proveedores autorizados.
- Múltiples usuarios o finanzas compartidas.
- Varias monedas.
- Instaladores nativos y aplicación móvil.
- Compras en cuotas y compromisos futuros.
- Modelos de proyección más avanzados.
- Notificaciones externas configurables.

Pagos y cancelaciones automáticas requieren una especificación separada y no se consideran una extensión implícita de este producto.

## 18. Preguntas abiertas

No quedan preguntas funcionales bloqueantes para redactar el diseño técnico. Deben validarse durante el piloto:

1. ¿Los umbrales de 85%, dos días, tres días y 10% producen una tasa aceptable de falsos positivos?
2. ¿La lista inicial de categorías representa adecuadamente los gastos de usuarios chilenos?
3. ¿El usuario comprende la diferencia entre ahorro potencial recurrente, puntual y ahorro realizado?
4. ¿El rendimiento objetivo de 50.000 filas representa los archivos reales del piloto?

Decisiones pendientes exclusivas del diseño técnico:

- Contratos internos y separación de componentes.
- Persistencia física, migraciones y procedimiento manual de recuperación.
- Manejo seguro de claves API.
- Adaptación del contrato de API compatible y selección del modelo inicial.
- Empaquetado y arranque multiplataforma.
- Estrategia de pruebas, telemetría local y registros técnicos.

## 19. Decisiones tomadas

1. Usuario único y finanzas personales individuales.
2. Importación manual semanal desde CSV o Excel.
3. Mapeos reutilizables para múltiples formatos bancarios.
4. Una moneda: CLP, con configuración inicial `es-CL`.
5. Presupuesto mensual general y límites por categoría, sin rollover.
6. KPI de cumplimiento basado únicamente en el presupuesto general.
7. Clasificación automática desde 85% y revisión por debajo del umbral.
8. Reglas explícitas del usuario con prioridad máxima.
9. Duplicados exactos automáticos y posibles duplicados confirmados.
10. Transferencias propias y pagos de tarjetas excluidos tras confirmación.
11. Ingresos visibles, pero fuera del consumo del presupuesto.
12. Sin devoluciones, reversas ni cuotas en el piloto.
13. Suscripciones confirmadas después de tres cobros compatibles.
14. Alerta de aumento al superar 5% y CLP 500 simultáneamente.
15. Alertas presupuestarias al 80%, 100% y exceso proyectado.
16. Ahorro potencial solo después de confirmación del usuario.
17. Acciones sugeridas sin ejecución financiera.
18. Datos crudos locales y contexto externo anonimizado.
19. OpenAI como configuración inicial, con cambio a otras APIs compatibles.
20. Sin modelos locales.
21. Sin autenticación ni cifrado propios en el MVP; seguridad delegada al SO.
22. Solo el último respaldo automático previo a importación.
23. Sin borrado, restauración ni exportación desde la interfaz del piloto.
24. Recordatorio interno después de siete días sin importar.
25. Especificación funcional separada del diseño técnico.

## 20. Próximos pasos

1. Revisar y aprobar esta especificación funcional.
2. Elaborar el diseño técnico usando esta especificación como fuente de verdad.
3. Resolver las decisiones técnicas enumeradas en la sección 18.
4. Crear una matriz de trazabilidad `FR -> componente -> prueba`.
5. Preparar archivos bancarios sintéticos para CSV/XLSX, duplicados, transferencias y suscripciones.
6. Crear un plan de implementación por incrementos verticales.
7. Implementar primero importación, normalización y revisión; después presupuesto y suscripciones; finalmente asistente y métricas.
8. Ejecutar una validación piloto con datos anonimizados y medir correcciones, falsos positivos, tiempo de revisión y comprensión de alertas.
