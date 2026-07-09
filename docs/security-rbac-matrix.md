# API authorization matrix

`yes` means permitted, `403` means an authenticated role is explicitly denied, and `public` means no token is required. Every protected endpoint returns `401` for a missing, invalid, or expired token.

| Endpoint group | Operator | Planner | Admin |
|---|---:|---:|---:|
| `POST /auth/register` | public Operator signup | not supported | not supported |
| `POST /auth/login`, `/auth/refresh` | public | public | public |
| `/users/me`, `/notifications/me` | yes | yes | yes |
| `/vehicles`, `/vehicles/me` | yes | 403 | 403 |
| `/videos/upload`, `/videos/me`, `DELETE /videos/{id}` | yes | 403 | 403 |
| `POST /tickets` | yes | yes | 403 |
| `GET/PATCH/DELETE /tickets` administration | 403 | 403 | yes |
| `/hazards`, `GET /zones`, `/videos/{id}/hazards`, protected video content | 403 | yes | yes |
| `DELETE /hazards/{id}` (soft resolution) | 403 | yes | yes |
| `POST/PATCH/DELETE /zones` | 403 | 403 | yes |
| `/reports/export` | 403 | yes | yes |
| `/admin/users`, `/admin/config`, `/admin/audit-logs` | 403 | 403 | yes |

Public registration is intentionally restricted to Operator accounts by request validation. Planner access is granted by Admin role change or by the local seed script.

The negative combinations and anonymous cases are automated in `backend/tests/api/test_rbac_matrix.py`. Video files have no static route; authorized Planner/Admin requests stream them only through `/api/v1/videos/{id}/content`.
