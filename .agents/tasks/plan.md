# Implementation Plan

## Context

- **Stack:** Python 3.11 + Flask, SQLAlchemy, Bootstrap 5, PostgreSQL (SQLite for tests)
- **Test command:** `python -m unittest discover -s tests` (run from project root)
- **Conventions:** All POST forms include `{% include '_csrf.html' %}`. Decorators ordered `@login_required` then `@require_admin`/`@require_mesero`. New routes only — do not modify existing ones. `db.get_or_404()` for single-object lookups. `flash()` + `redirect()` for all POST outcomes.

---

## FEAT-001: Order Cancellation

- [ ] 1. Add `cancelar_pedido` route to `app/routes/mesero.py`.
      Add `POST /pedido/<int:pedido_id>/cancelar` decorated `@login_required`, `@require_mesero`. Fetch with `_pedido_visible(pedido_id)`. Reject if `pedido.estado not in ('pendiente', 'en_preparacion')` — flash warning, redirect to `mesero.ver_pedido`. Otherwise: set `pedido.estado = 'cancelado'`; for each `pedido_mesa` in `pedido.mesas_pedido`, query `Pedido.query.join(PedidoMesa).filter(PedidoMesa.mesa_id==mesa.id, Pedido.id!=pedido.id, Pedido.estado.in_(('pendiente','en_preparacion','listo'))).count()` — if 0 set `mesa.estado = 'disponible'` (mirrors `entregar_pedido`); if `pedido.domicilio is not None` set `pedido.domicilio.estado = 'cancelado'`; `db.session.commit()`; flash success; redirect to `mesero.index`.
      Files: `app/routes/mesero.py`
      Verify: `python -m unittest discover -s tests` — all tests pass.

- [ ] 2. Add `cancelar_pedido` route to `app/routes/admin.py`.
      Add `from ..models.pedido_mesa import PedidoMesa` import. Add `POST /admin/pedido/<int:pedido_id>/cancelar` decorated `@login_required`, `@require_admin`. Fetch with `db.get_or_404(Pedido, pedido_id)`. Identical cancellation logic: check estado, free tables, cancel domicilio, commit, flash, redirect to `admin.index`.
      Files: `app/routes/admin.py`
      Verify: `python -m unittest discover -s tests` — all tests pass.

- [ ] 3. Add "Cancelar pedido" button to `app/templates/mesero/ver_pedido.html`.
      Inside the right column, after the last existing form block, add:
      ```jinja
      {% if pedido.estado in ('pendiente', 'en_preparacion') %}
      <form method="POST"
            action="{{ url_for('mesero.cancelar_pedido', pedido_id=pedido.id) }}"
            class="mt-2"
            onsubmit="return confirm('¿Cancelar pedido #{{ pedido.id }}? Esta acción no se puede deshacer.')">
        {% include '_csrf.html' %}
        <button type="submit" class="btn btn-danger w-100">
          <i class="bi bi-x-circle"></i> Cancelar pedido
        </button>
      </form>
      {% endif %}
      ```
      Files: `app/templates/mesero/ver_pedido.html`
      Verify: `python -m unittest discover -s tests` — all tests pass.

- [ ] 4. Add cancel button per row in `app/templates/mesero/index.html`.
      Inside each card's `card-footer` div (after the existing Entregar/En ruta buttons), add:
      ```jinja
      {% if pedido.estado in ('pendiente', 'en_preparacion') %}
      <form method="POST"
            action="{{ url_for('mesero.cancelar_pedido', pedido_id=pedido.id) }}"
            class="flex-fill"
            onsubmit="return confirm('¿Cancelar pedido #{{ pedido.id }}?')">
        {% include '_csrf.html' %}
        <button type="submit" class="btn btn-outline-danger btn-sm w-100">
          <i class="bi bi-x-circle"></i> Cancelar
        </button>
      </form>
      {% endif %}
      ```
      Files: `app/templates/mesero/index.html`
      Verify: `python -m unittest discover -s tests` — all tests pass.

- [ ] 5. Add integration test `test_mesero_can_cancel_pending_order` to `tests/integration/test_workflows.py`.
      Create Mesero, login, POST `/mesero/nuevo-pedido` (salon, mesa 1, producto 1, cantidad 1). Verify pedido created, mesa ocupada. POST `/mesero/pedido/<id>/cancelar`. Assert `pedido.estado == 'cancelado'` and `mesa.estado == 'disponible'`. Also assert cancelling a `listo` order does NOT change its estado.
      Files: `tests/integration/test_workflows.py`
      Verify: `python -m unittest discover -s tests` — all tests pass including the new test.

---

## FEAT-002: Full Mesa CRUD

- [ ] 6. Add `nueva_mesa` route to `app/routes/admin.py`.
      `POST /admin/mesas/nueva` decorated `@login_required`, `@require_admin`. Read `numero` and `capacidad` from form; validate both are integers >= 1; check `Mesa.query.filter_by(numero=int(numero)).first() is None` (uniqueness). On any error: flash danger, redirect to `admin.mesas`. On success: `db.session.add(Mesa(numero=int(numero), capacidad=int(capacidad)))`, commit, flash success, redirect to `admin.mesas`.
      Files: `app/routes/admin.py`
      Verify: `python -m unittest discover -s tests` — all tests pass.

- [ ] 7. Add `editar_mesa` route to `app/routes/admin.py`.
      `POST /admin/mesas/<int:mesa_id>/editar` decorated `@login_required`, `@require_admin`. Fetch with `db.get_or_404(Mesa, mesa_id)`. Validate `nuevo_numero` and `nueva_capacidad` as integers >= 1; uniqueness: `Mesa.query.filter(Mesa.numero == int(nuevo_numero), Mesa.id != mesa_id).first() is None`. Update `mesa.numero` and `mesa.capacidad`, commit, flash success, redirect to `admin.mesas`.
      Files: `app/routes/admin.py`
      Verify: `python -m unittest discover -s tests` — all tests pass.

- [ ] 8. Add `eliminar_mesa` route to `app/routes/admin.py`.
      `POST /admin/mesas/<int:mesa_id>/eliminar` decorated `@login_required`, `@require_admin`. Fetch with `db.get_or_404(Mesa, mesa_id)`. Check: `Pedido.query.join(PedidoMesa).filter(PedidoMesa.mesa_id == mesa_id, Pedido.estado.in_(['pendiente','en_preparacion','listo'])).count()`. If > 0: flash danger message, redirect to `admin.mesas`. Otherwise: `db.session.delete(mesa)`, commit, flash success, redirect to `admin.mesas`. Requires `PedidoMesa` import (add it if not already present from step 2).
      Files: `app/routes/admin.py`
      Verify: `python -m unittest discover -s tests` — all tests pass.

- [ ] 9. Overhaul `app/templates/admin/mesas.html` with CRUD controls.
      Keep all existing CSS and color classes. Changes:
      - Add a "Nueva mesa" button (btn-warning) next to the `<h4>` title that triggers `#createMesaModal`.
      - Add Bootstrap 5 modal `#createMesaModal` with a form `POST` to `url_for('admin.nueva_mesa')`, fields `numero` (number, min=1, required) and `capacidad` (number, min=1, value=4, required), and `{% include '_csrf.html' %}`.
      - Inside the `{% for mesa in mesas %}` loop, below the existing estado badge in each card body, add: an "Editar" button (btn-outline-secondary btn-sm, data-bs-toggle="modal", data-bs-target="#editModal{{ mesa.id }}") and a Delete form (`POST` to `url_for('admin.eliminar_mesa', mesa_id=mesa.id)`, `{% include '_csrf.html' %}`, btn-outline-danger btn-sm, `onsubmit="return confirm('¿Eliminar mesa {{ mesa.numero }}?')"`).
      - Add per-mesa edit modal `#editModal{{ mesa.id }}` inside the loop — form `POST` to `url_for('admin.editar_mesa', mesa_id=mesa.id)`, `{% include '_csrf.html' %}`, inputs `nuevo_numero` (pre-filled with `mesa.numero`) and `nueva_capacidad` (pre-filled with `mesa.capacidad`).
      - Estado badge already uses `bg-success`/`bg-danger` — preserve as-is.
      Files: `app/templates/admin/mesas.html`
      Verify: `python -m unittest discover -s tests` — all tests pass.

- [ ] 10. Add integration test `test_admin_can_create_edit_delete_mesa` to `tests/integration/test_workflows.py`.
       Create Administrador, login. POST `/admin/mesas/nueva` (numero=5, capacidad=6) → verify Mesa exists. POST `/admin/mesas/<id>/editar` (nuevo_numero=5, nueva_capacidad=8) → verify capacidad==8. Create a Mesero + active pedido on Mesa 1 (from setUp), then POST `/admin/mesas/1/eliminar` → verify Mesa 1 still exists (blocked). POST `/admin/mesas/<id>/eliminar` on the new mesa (no active orders) → verify it's deleted.
       Files: `tests/integration/test_workflows.py`
       Verify: `python -m unittest discover -s tests` — all tests pass including the new test.

---

## Final step

- [ ] 11. Commit all changes.
       Stage all modified files and commit with message: `feat: add order cancellation and full mesa CRUD`.
       Files: all modified files above.
       Verify: `git status` shows a clean working tree; `python -m unittest discover -s tests` passes.
