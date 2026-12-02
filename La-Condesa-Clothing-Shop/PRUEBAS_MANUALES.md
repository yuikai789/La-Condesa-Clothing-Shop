# Guía de pruebas manuales - La Condesa

Checklist para validar el sistema completo **desde el navegador**, sin consola ni comandos.
Pensada para ejecutarse sobre una app ya arrancada o desplegada. Marca cada casilla cuando
el resultado coincida con lo esperado.

> Si necesitas instalar dependencias, inicializar la base o arrancar el servidor tú mismo,
> eso sí requiere consola: está al final, en el **Apéndice para desarrollador**.

---

## 0. Antes de empezar (solo navegador)

- [ ] Abrir la URL de la app: `http://localhost:5000` si ya está corriendo, o la URL pública (Render).
- [ ] Tener a mano las credenciales:
  - Admin: `admin@lacondesa.com` / `Admin123!` (o las configuradas en el servidor).
  - Superusuario: el `SUPERUSER_EMAIL` / `SUPERUSER_PASSWORD` configurados (si aplica).
- [ ] Preparar en el equipo 2–3 imágenes de prueba (JPG/PNG/WEBP) y un archivo `.txt` para probar rechazos.
- [ ] (Opcional) Abrir las DevTools del navegador (F12) para revisar red y consola.

Resultado esperado: la app responde y existe la cuenta admin.

---

## 1. Revisión visual de la interfaz

- [ ] Los campos de formulario (login, registro, y páginas de admin) tienen **borde visible** (gris) y foco dorado.
- [ ] Los botones "Ver Detalle" del catálogo y "Editar"/"Perfil" del admin son **visibles** (no blanco sobre blanco).
- [ ] Los iconos se ven en login, registro, recuperación y en la página "Nosotros".
- [ ] Imágenes de producto en Inicio y Catálogo: **completas (sin recortes)** y centradas.
- [ ] Detalle de producto: imagen completa, centrada y sin salirse de la tarjeta.
- [ ] Carrito: miniatura del producto centrada y completa.
- [ ] Pedido: QR y comprobante de pago **centrados y completos**, sin desbordar la pantalla.
- [ ] Badge "Listo" con color morado; "Pendiente" legible (texto oscuro sobre amarillo).
- [ ] Páginas de error 403/404/500 muestran el número en dorado.
- [ ] Ventanas de gestión: al aplicar filtros en Catálogo (categoría, talla, precio), los valores **se mantienen** tras aplicar.
- [ ] Guardar y recargar: no aparecen botones ni textos "invisibles".

Resultado esperado: interfaz coherente, legible y sin imágenes recortadas ni desbordadas.

---

## 2. Registro, login y sesión

- [ ] Registro en `/auth/register` con datos válidos. Con verificación de correo desactivada, inicia sesión automáticamente.
- [ ] Registro con email ya existente: error "El correo ya está registrado".
- [ ] Registro con contraseña débil (corta, sin mayúscula/número): errores de validación.
- [ ] Registro con teléfono inválido: error de validación.
- [ ] Login válido: redirige al dashboard según el rol.
- [ ] Login con contraseña incorrecta: "Correo o contraseña inválidos".
- [ ] Login con una contraseña corta creada por el admin: **sí permite entrar** (ya no exige 8 caracteres en el login).
- [ ] Login con cuenta deshabilitada: mensaje de cuenta deshabilitada.
- [ ] Logout: cierra sesión y vuelve al inicio.
- [ ] Acceder a `/admin/*`, `/employee/*` o `/customer/*` sin sesión: redirige al login.

Resultado esperado: autenticación y control de acceso por rol funcionando.

---

## 3. Superusuario

> Solo si configuraste `SUPERUSER_EMAIL` y `SUPERUSER_PASSWORD` en el servidor.
> El superusuario es la cuenta superior, por encima del administrador.

- [ ] Iniciar sesión con las credenciales del superusuario.
- [ ] Entra directamente al panel de administración (`/admin/dashboard`).
- [ ] El menú superior muestra la opción "Admin".
- [ ] El superusuario puede entrar a todas las secciones de admin (usuarios, productos, órdenes, reportes, auditoría).
- [ ] En `/admin/users`, la cuenta del superusuario **no aparece** en la lista.
- [ ] El formulario de crear/editar usuario **no ofrece** el rol "Superusuario".
- [ ] Cerrar sesión e iniciar como admin: el panel del administrador sigue funcionando normalmente.
- [ ] Con el admin, abrir `/admin/users`: no se ve ni se puede gestionar al superusuario.

Resultado esperado: el superusuario opera por encima del admin y permanece oculto/protegido en la gestión.

---

## 4. Como administrador - Usuarios

- [ ] Entrar a `/admin/users`.
- [ ] Crear un empleado (rol `employee`) con contraseña válida.
- [ ] Crear un cliente (rol `customer`).
- [ ] Intentar crear usuario con email duplicado: error.
- [ ] Intentar crear usuario sin contraseña: error.
- [ ] Editar nombre, email, teléfono y rol de un usuario.
- [ ] Intentar cambiar el email a uno ya usado por otro usuario: error.
- [ ] Desactivar un usuario y comprobar que no puede iniciar sesión.
- [ ] Intentar eliminarse a sí mismo: bloqueado.
- [ ] Intentar eliminar un usuario con pedidos: bloqueado (sugiere desactivarlo).
- [ ] Eliminar un usuario sin pedidos: se elimina correctamente.
- [ ] Verificar paginación de usuarios si hay más de una página.

Resultado esperado: CRUD de usuarios con validaciones y restricciones.

---

## 5. Como administrador - Productos

- [ ] Entrar a `/admin/products` y crear un producto con nombre, descripción, precio, categoría, tallas/stock y colores.
- [ ] Crear producto con varias tallas (ej. `S,M,L`) y stock por talla.
- [ ] Subir imagen (PNG/JPG/WEBP) al crear el producto.
- [ ] Ver la imagen del producto **completa y centrada** en Catálogo, Inicio y Detalle.
- [ ] Intentar subir archivo no permitido (ej. `.txt`): error de validación de imagen.
- [ ] Crear producto con precio inválido o negativo: error.
- [ ] Crear producto con categoría inexistente: error.
- [ ] Editar producto (nombre, precio, categoría, descripción, activo).
- [ ] Desmarcar "Activo" y comprobar que no aparece en el catálogo ni se puede comprar.
- [ ] Eliminar un producto sin pedidos: se elimina.
- [ ] Intentar eliminar un producto con pedidos: bloqueado (sugiere desactivarlo).
- [ ] Verificar paginación de productos.

Resultado esperado: gestión de productos e imágenes con validaciones y visualización correcta.

---

## 6. Como administrador - Inventario

- [ ] Entrar a `/admin/inventory`.
- [ ] Registrar movimiento `purchase` (entrada): el stock aumenta.
- [ ] Registrar movimiento `return` (devolución): el stock aumenta.
- [ ] Registrar movimiento `loss` (pérdida): el stock disminuye.
- [ ] Intentar `loss` mayor al stock disponible: error "Stock insuficiente".
- [ ] Intentar cantidad 0 o negativa: error.
- [ ] Intentar talla inexistente: error.
- [ ] Verificar que cada movimiento aparece en el historial con usuario, tipo y motivo.
- [ ] Producto con stock total bajo: aparece en alertas de bajo stock.
- [ ] Producto inactivo con stock bajo: NO aparece en alertas.

Resultado esperado: inventario consistente, sin stock negativo y con historial.

---

## 7. Como cliente - Catálogo y carrito

- [ ] Abrir `/catalog` y probar filtros: categoría, talla, precio mínimo/máximo.
- [ ] Tras aplicar un filtro, los campos mantienen el valor elegido.
- [ ] Buscar una talla sin stock con el filtro: no deben aparecer esos productos.
- [ ] Abrir el detalle de un producto **sin sesión**: muestra "Inicia sesión para comprar" y no el botón de añadir.
- [ ] Iniciar sesión como cliente y abrir el detalle del producto.
- [ ] Añadir al carrito: mensaje inline (sin `alert`), el badge del menú se actualiza.
- [ ] Añadir el mismo producto/talla/color otra vez: la cantidad se **suma** (no se sobrescribe).
- [ ] Añadir una cantidad mayor al máximo permitido (10 por defecto): error claro.
- [ ] Añadir cantidad 0 o negativa: error.
- [ ] Añadir producto inactivo, talla inexistente o color inexistente: error.
- [ ] Añadir más unidades que el stock disponible: "Stock insuficiente. Disponible: N".
- [ ] En `/customer/cart`, cambiar cantidad: subtotal y total se actualizan sin recargar.
- [ ] Eliminar un artículo: la fila desaparece sin recargar.
- [ ] Limpiar carrito: aparece el estado vacío.
- [ ] La miniatura del producto en el carrito se ve completa y centrada.
- [ ] El badge del menú se oculta cuando no hay artículos.

Resultado esperado: carrito dinámico, validado y sin recargas completas.

---

## 8. Como cliente - Checkout y comprobante

- [ ] Con carrito vacío, abrir `/customer/checkout`: redirige al carrito con aviso.
- [ ] Con productos, verificar subtotal, IVA 16% y total en el resumen.
- [ ] Finalizar compra: se crea el pedido y redirige a `/customer/orders/<id>`.
- [ ] Verificar estado inicial "Pendiente de pago" y pago pendiente.
- [ ] Verificar que el stock queda reservado (no visible como disponible para otros).
- [ ] Subir comprobante de pago (PNG/JPG): se muestra la miniatura **completa y centrada**.
- [ ] Subir archivo no permitido (ej. `.txt`): rechazado.
- [ ] Subir sin seleccionar archivo: aviso.
- [ ] Intentar subir comprobante a un pedido cancelado: rechazado.
- [ ] Intentar subir comprobante a un pedido ya verificado: rechazado.
- [ ] Intentar acceder al comprobante de otro cliente: 403.
- [ ] Intentar acceder a un pedido ajeno desde `/customer/orders/<id>`: redirige.
- [ ] Ver `/customer/orders` y `/customer/dashboard`: listan los pedidos del cliente.
- [ ] El QR del recibo se ve completo y centrado en el detalle del pedido.

Resultado esperado: checkout y comprobantes seguros, consistentes y bien mostrados.

---

## 9. Como empleado - Ciclo del pedido

- [ ] Iniciar sesión con el empleado y revisar `/employee/dashboard`.
- [ ] Verificar métricas: pedidos recientes, pendientes de pago, bajo stock, ventas.
- [ ] Abrir `/employee/orders` y filtrar por estado.
- [ ] Intentar confirmar pago de un pedido sin comprobante: error.
- [ ] Confirmar pago de un pedido con comprobante: estado "Pagado" y pago verificado.
- [ ] Preparar el pedido: estado "Preparando".
- [ ] Marcar listo: estado "Listo para recoger", se genera QR y (si hay correo) se envía aviso.
- [ ] Entregar: estado "Entregado", baja el stock real y se registra movimiento de venta.
- [ ] Verificar que no se puede preparar un pedido no pagado.
- [ ] Verificar que no se puede entregar un pedido que no está listo.
- [ ] Revisar `/employee/sales`: resumen de 30 días y top productos.

Resultado esperado: transiciones de estado válidas y descuento de stock al entregar.

---

## 10. Como administrador - Pedidos y cierre

- [ ] En `/admin/orders`, repetir acciones del ciclo (confirmar, preparar, listo, entregar).
- [ ] Cancelar un pedido pendiente o pagado: estado "Cancelado", pago cancelado y reserva liberada.
- [ ] Intentar cancelar un pedido en preparación, listo o entregado: bloqueado.
- [ ] Verificar que al cancelar no se modifica el stock físico, solo la reserva.
- [ ] El badge "Listo" se ve morado y legible.

Resultado esperado: administración completa de pedidos con reglas de transición.

---

## 11. Reportes y auditoría (admin)

- [ ] Abrir `/admin/analytics`: ventas, top productos y bajo stock.
- [ ] Descargar los CSV de ventas y productos desde los botones de la página.
- [ ] Abrir `/admin/financial-reports` y probar rangos 7/15/30/90/365 días.
- [ ] Descargar los CSV de resumen, ventas mensuales, rentabilidad y estados.
- [ ] Verificar que los montos del reporte coinciden con pedidos entregados.
- [ ] El badge "Pendiente de pago" del reporte es legible (texto oscuro).
- [ ] Abrir `/admin/audit-logs` y filtrar por tipo de entidad y acción.
- [ ] Usar "Exportar como CSV": descarga un archivo con los registros visibles, sin errores.
- [ ] Editar perfil de empleado en `/admin/employees` (cargo, fecha de ingreso, salario, contacto, notas).
- [ ] Intentar editar perfil de un usuario que no es empleado/admin: bloqueado.
- [ ] Verificar paginación en empleados (conserva filtros si los hay).

Resultado esperado: reportes correctos y auditoría trazable.

---

## 12. Seguridad y permisos

- [ ] Cliente accede a `/admin/dashboard` y `/employee/dashboard`: 403.
- [ ] Empleado accede a `/admin/users`: 403.
- [ ] Admin accede a `/customer/dashboard`: 403.
- [ ] Enviar un formulario sin token CSRF (si puedes manipularlo): rechazado.
- [ ] Probar el límite de intentos de login: tras varios fallos, se bloquea temporalmente.
- [ ] El superusuario no puede ser creado, editado ni eliminado desde el panel del admin.
- [ ] La cuenta del superusuario no aparece en la gestión de usuarios.

Resultado esperado: aislamiento por rol y protecciones activas.

---

## 13. Recuperación y verificación de correo (opcional)

> Requiere un buzón de correo real o un servidor SMTP configurado.

- [ ] Registrarse y abrir el correo de verificación; el enlace valida la cuenta.
- [ ] Reenviar verificación desde `/auth/resend-verification`.
- [ ] Con verificación obligatoria activada, no se puede iniciar sesión sin verificar.
- [ ] Usar "Olvidé mi contraseña": llega el correo y el enlace permite resetear.
- [ ] Token expirado o alterado: se rechaza.
- [ ] Un enlace de reset de un usuario no sirve para otro.

Resultado esperado: flujos de email seguros con tokens firmados y caducidad.

---

## 14. Prueba en servidor desplegado (Render/Producción)

- [ ] Abrir la URL pública y navegar Inicio, Catálogo, Nosotros y Contacto.
- [ ] Iniciar sesión como admin y como superusuario.
- [ ] Repetir un flujo corto: crear producto → comprar → subir comprobante → confirmar pago → listo → entregar.
- [ ] Verificar que pedidos, usuarios e imágenes persisten tras un reinicio del servicio.
- [ ] Revisar que no aparecen errores 500 en el uso normal.

Resultado esperado: la app funciona de extremo a extremo en producción.

---

## Apéndice para desarrollador (requiere consola)

Solo si necesitas ejecutar el proyecto en tu equipo o correr las pruebas automatizadas.

- Instalar dependencias: `python -m pip install -r requirements.txt`
- Inicializar la base de datos: `python init_db.py` (idempotente)
- Arrancar la app: `python app.py` y abrir `http://localhost:5000`
- (Opcional) SMTP local: `docker run -d -p 1025:1025 -p 8025:8025 axllent/mailpit` y abrir `http://localhost:8025`
- Suite de pruebas: `python -m pytest tests -q`
- Cobertura: `python -m coverage run -m pytest tests -q && python -m coverage report`

Resultado esperado actual: **126 tests OK**.

Variables relevantes en producción: `SECRET_KEY`, `FLASK_ENV=production`, `DATABASE_URL`,
`ADMIN_EMAIL`, `ADMIN_PASSWORD`, `SUPERUSER_EMAIL`, `SUPERUSER_PASSWORD`, `STORAGE_BACKEND` y `S3_*`.
