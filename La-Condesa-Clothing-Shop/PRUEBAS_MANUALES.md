# Guía de pruebas manuales - La Condesa

Checklist para validar el sistema completo por tu cuenta, como administrador, empleado y cliente.
Marca cada casilla cuando el resultado coincida con el esperado.

---

## 0. Preparación del entorno

- [ ] Instalar dependencias: `python -m pip install -r requirements.txt`
- [ ] Inicializar la base de datos: `python init_db.py` (es idempotente, se puede repetir)
- [ ] Arrancar la app: `python app.py`
- [ ] Abrir http://localhost:5000
- [ ] Confirmar credenciales de admin: `admin@lacondesa.com` / `Admin123!`
- [ ] (Opcional) Levantar un SMTP local para ver correos: `docker run -d -p 1025:1025 -p 8025:8025 axllent/mailpit` y abrir http://localhost:8025
- [ ] (Opcional) Verificar que la app crea `instance/` y `instance/receipts/`

Resultado esperado: la app responde en el puerto 5000 y existe la cuenta admin.

---

## 1. Registro, login y sesión

- [ ] Registro en `/auth/register` con datos válidos. Con `REQUIRE_EMAIL_VERIFICATION=false` debe iniciar sesión automáticamente.
- [ ] Registro con email ya existente: error "El correo ya está registrado".
- [ ] Registro con contraseña débil (corta, sin mayúscula/número/símbolo): errores de validación.
- [ ] Registro con teléfono inválido: error de validación.
- [ ] Login válido: redirige al dashboard según rol.
- [ ] Login con contraseña incorrecta: mensaje "Correo o contraseña inválidos".
- [ ] Login con cuenta deshabilitada (admin desactiva un usuario): mensaje de cuenta deshabilitada.
- [ ] Logout: solo por POST (`GET /auth/logout` devuelve 405).
- [ ] Intentar acceder a `/admin/*`, `/employee/*`, `/customer/*` sin sesión: redirige a login.
- [ ] Recordar que el login ignora `?next=` y siempre lleva al dashboard del rol.

Resultado esperado: autenticación y control de acceso por rol funcionando.

---

## 2. Como administrador - Usuarios

- [ ] Entrar a `/admin/users`.
- [ ] Crear un empleado (rol `employee`) con contraseña válida.
- [ ] Crear un cliente (rol `customer`).
- [ ] Intentar crear usuario con email duplicado: error.
- [ ] Intentar crear usuario sin contraseña o con contraseña > 72 bytes: error.
- [ ] Editar nombre, email, teléfono y rol de un usuario.
- [ ] Intentar cambiar el email a uno ya usado por otro usuario: error.
- [ ] Desactivar un usuario (`is_active` off) y comprobar que no puede iniciar sesión.
- [ ] Intentar eliminarse a sí mismo: bloqueado.
- [ ] Intentar eliminar un usuario con pedidos: bloqueado (sugiere desactivarlo).
- [ ] Eliminar un usuario sin pedidos: se elimina correctamente.
- [ ] Verificar paginación de usuarios si hay más de una página.

Resultado esperado: CRUD de usuarios con validaciones y restricciones.

---

## 3. Como administrador - Productos

- [ ] Entrar a `/admin/products` y crear un producto con nombre, descripción, precio, categoría, tallas/stock y colores.
- [ ] Crear producto con varias tallas (ej. `S,M,L`) y stock por talla.
- [ ] Subir imagen (PNG/JPG/WEBP) al crear el producto.
- [ ] Intentar subir archivo no permitido (ej. `.txt`): error de validación de imagen.
- [ ] Crear producto con precio inválido o negativo: error.
- [ ] Crear producto con categoría inexistente: error.
- [ ] Editar producto (nombre, precio, categoría, descripción, activo).
- [ ] Desmarcar `is_active` y comprobar que no aparece en catálogo ni se puede comprar.
- [ ] Eliminar un producto sin pedidos: se elimina.
- [ ] Intentar eliminar un producto con pedidos: bloqueado (sugiere desactivarlo).
- [ ] Verificar paginación de productos.

Resultado esperado: gestión de productos e imágenes con validaciones.

---

## 4. Como administrador - Inventario

- [ ] Entrar a `/admin/inventory`.
- [ ] Registrar movimiento `purchase` (entrada): el stock aumenta.
- [ ] Registrar movimiento `return` (devolución): el stock aumenta.
- [ ] Registrar movimiento `loss` (pérdida): el stock disminuye.
- [ ] Intentar `loss` mayor al stock disponible: error "Stock insuficiente".
- [ ] Intentar cantidad 0 o negativa: error.
- [ ] Intentar talla inexistente: error.
- [ ] Verificar que cada movimiento aparece en el historial con usuario, tipo y motivo.
- [ ] Producto con stock total ≤ 5 (`LOW_STOCK_THRESHOLD`): aparece en alertas de bajo stock.
- [ ] Producto inactivo con stock bajo: NO aparece en alertas.

Resultado esperado: inventario consistente, sin stock negativo y con historial.

---

## 5. Como cliente - Catálogo y carrito

- [ ] Abrir `/catalog` y probar filtros: categoría, talla, precio mínimo/máximo.
- [ ] Buscar una talla sin stock con el filtro: no deben aparecer esos productos.
- [ ] Abrir el detalle de un producto **sin sesión**: debe mostrar "Inicia sesión para comprar" y no el botón de añadir.
- [ ] Iniciar sesión como cliente y abrir el detalle del producto.
- [ ] Añadir al carrito: aparece mensaje inline (sin `alert`), el badge del menú se actualiza.
- [ ] Añadir el mismo producto/talla/color otra vez: la cantidad se **suma** (no se sobrescribe).
- [ ] Añadir una cantidad mayor a `CART_MAX_QUANTITY` (10 por defecto): error claro.
- [ ] Añadir cantidad 0 o negativa: error.
- [ ] Añadir producto inactivo, talla inexistente o color inexistente: error.
- [ ] Añadir más unidades que el stock disponible: "Stock insuficiente. Disponible: N".
- [ ] En `/customer/cart`, cambiar cantidad: subtotal y total se actualizan sin recargar.
- [ ] Eliminar un artículo: la fila desaparece sin recargar.
- [ ] Limpiar carrito: aparece el estado vacío.
- [ ] Confirmar en DevTools → Network que `POST /customer/cart` envía JSON y devuelve `{success, message, cart}`.
- [ ] Dejar el carrito inactivo más de `CART_TTL_MINUTES` (60 por defecto): al volver, el carrito debe estar vacío.
- [ ] Comprobar que el badge se oculta cuando `item_count` es 0.

Resultado esperado: carrito dinámico, validado y sin recargas completas.

---

## 6. Como cliente - Checkout y comprobante

- [ ] Con carrito vacío, abrir `/customer/checkout`: redirige al carrito con aviso.
- [ ] Con productos, verificar subtotal, IVA 16% y total en el resumen.
- [ ] Finalizar compra: se crea el pedido y redirige a `/customer/orders/<id>`.
- [ ] Verificar estado inicial `Pendiente de pago` y `payment_status` pendiente.
- [ ] Verificar que el stock queda reservado (no visible como disponible para otros).
- [ ] Subir comprobante de pago (PNG/JPG): se muestra la miniatura.
- [ ] Subir archivo no permitido (ej. `.txt`): rechazado.
- [ ] Subir sin seleccionar archivo: aviso.
- [ ] Intentar subir comprobante a un pedido cancelado: rechazado.
- [ ] Intentar subir comprobante a un pedido ya verificado: rechazado.
- [ ] Intentar acceder al comprobante de otro cliente: 403.
- [ ] Intentar acceder a un pedido ajeno desde `/customer/orders/<id>`: redirige.
- [ ] Ver `/customer/orders` y `/customer/dashboard`: listan los pedidos del cliente.
- [ ] Confirmar que el comprobante NO es accesible por `/static/receipts/...` (404).

Resultado esperado: checkout y comprobantes seguros y consistentes.

---

## 7. Como empleado - Ciclo del pedido

- [ ] Login con el empleado y revisar `/employee/dashboard`.
- [ ] Verificar métricas: pedidos recientes, pendientes de pago, bajo stock, ventas.
- [ ] Abrir `/employee/orders` y filtrar por estado.
- [ ] Intentar **confirmar pago** de un pedido sin comprobante: error.
- [ ] Confirmar pago de un pedido con comprobante: estado `Pagado` y `payment_status` verificado.
- [ ] **Preparar** el pedido: estado `Preparando`.
- [ ] **Marcar listo**: estado `Listo para recoger`, se genera QR y se envía aviso (si hay SMTP).
- [ ] **Entregar**: estado `Entregado`, baja el stock real y se registra movimiento `sale`.
- [ ] Verificar que no se puede preparar un pedido no pagado.
- [ ] Verificar que no se puede entregar un pedido que no está listo.
- [ ] Revisar `/employee/sales`: resumen de 30 días y top productos.

Resultado esperado: transiciones de estado válidas y descuento de stock al entregar.

---

## 8. Como administrador - Pedidos y cierre

- [ ] En `/admin/orders`, repetir acciones del ciclo (confirmar, preparar, listo, entregar).
- [ ] Cancelar un pedido en `pending_payment` o `paid`: estado `Cancelado`, pago cancelado y reserva liberada.
- [ ] Intentar cancelar un pedido `preparing`, `ready_for_pickup` o `delivered`: bloqueado.
- [ ] Verificar que al cancelar no se modifica el stock físico, solo la reserva.

Resultado esperado: administración completa de pedidos con reglas de transición.

---

## 9. Reportes y auditoría (admin)

- [ ] Abrir `/admin/analytics`: ventas diarias, top productos, bajo stock.
- [ ] Descargar CSV: `/admin/analytics/export?type=sales`, `type=products`, `type=summary`.
- [ ] Abrir `/admin/financial-reports` y probar rangos 7/15/30/90/365 días.
- [ ] Descargar CSV: `/admin/financial-reports/export?type=financial`, `monthly`, `profit`, `status`.
- [ ] Verificar que los montos del reporte coinciden con pedidos entregados.
- [ ] Abrir `/admin/audit-logs` y filtrar por tipo de entidad y acción.
- [ ] Confirmar que hay registros de: crear usuario/producto, actualizar estado, inventario y perfil.
- [ ] Editar perfil de empleado en `/admin/employees` (cargo, fecha de ingreso, salario, contacto, notas).
- [ ] Intentar editar perfil de un usuario que no es empleado/admin: bloqueado.
- [ ] Verificar paginación en empleados.

Resultado esperado: reportes correctos y auditoría trazable.

---

## 10. Seguridad y permisos

- [ ] Cliente accede a `/admin/dashboard` y `/employee/dashboard`: 403.
- [ ] Empleado accede a `/admin/users`: 403.
- [ ] Admin accede a `/customer/dashboard`: 403.
- [ ] Enviar POST sin token CSRF: rechazado (400).
- [ ] Probar rate limiting en login (10/min), registro (20/min) y recuperación si está habilitado.
- [ ] Verificar que las cookies de sesión usan `HttpOnly` y `SameSite`.
- [ ] En producción (`FLASK_ENV=production`), arrancar sin `SECRET_KEY` seguro: debe fallar a propósito.
- [ ] Confirmar que no se exponen secretos en respuestas ni logs.

Resultado esperado: aislamiento por rol y protecciones activas.

---

## 11. Recuperación y verificación de correo (opcional)

- [ ] Con SMTP local, registrarse y abrir el correo de verificación; el enlace valida la cuenta.
- [ ] Reenviar verificación desde `/auth/resend-verification`.
- [ ] Activar `REQUIRE_EMAIL_VERIFICATION=true` y comprobar que no se puede iniciar sesión sin verificar.
- [ ] Usar "Olvidé mi contraseña": llega el correo y el enlace permite resetear.
- [ ] Token expirado o alterado: debe rechazarse.
- [ ] Verificar que un enlace de reset de un usuario no sirve para otro.

Resultado esperado: flujos de email seguros con tokens firmados y caducidad.

---

## 12. Pruebas automatizadas

- [ ] Ejecutar la suite: `python -m pytest tests -q`
- [ ] Ejecutar cobertura: `python -m coverage run -m pytest tests -q && python -m coverage report`
- [ ] Confirmar que todos los tests pasan y la cobertura total es ≥ 85%.

Resultado esperado actual: 123 tests OK y cobertura ≈ 92%.

---

## 13. Prueba en servidor (Render/Producción)

- [ ] Configurar variables: `SECRET_KEY`, `FLASK_ENV=production`, `DATABASE_URL` (PostgreSQL), `ADMIN_EMAIL`, `ADMIN_PASSWORD`.
- [ ] Configurar `STORAGE_BACKEND=s3` y variables `S3_*` para persistir comprobantes.
- [ ] Confirmar que la app arranca y que las migraciones/tablas se crean.
- [ ] Repetir un flujo corto: crear producto → comprar → subir comprobante → confirmar pago → listo → entregar.
- [ ] Verificar que los pedidos, usuarios y comprobantes persisten tras un reinicio del servicio.
- [ ] Revisar logs del proveedor ante errores 500.
