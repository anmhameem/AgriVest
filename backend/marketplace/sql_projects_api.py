"""Direct SQL for F1 (projects), F2 (funding) and F8 (discovery/watchlist)."""

from decimal import Decimal
from urllib.parse import urlsplit

from django.db import transaction
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from marketplace.auth_api import require_auth
from marketplace.api_utils import ApiError, endpoint, body, integer, decimal, text, day, json
from marketplace.sql_db import rows, one, execute, insert


PROJECT_STATUSES = ('Seeking Funding', 'Funded', 'In Progress', 'Completed')

# Join projects with their farmland and farmer. Calculate approved funding
# separately so that joining other tables cannot inflate the total.
PROJECT_SELECT = """
    SELECT P.Project_ID AS id,
           P.Title,
           P.Description,
           P.Farmer_ID,
           U.Name AS farmer_name,
           F.Land_ID AS land_id,
           F.Location,
           F.Area,
           P.Funding_Target,
           P.Projected_Profit,
           P.Start_Date,
           P.End_Date,
           P.Status,
           COALESCE(
               (
                   SELECT SUM(I.Amount)
                   FROM INVESTMENT I
                   WHERE I.Project_ID = P.Project_ID
                     AND I.Status IN ('Confirmed', 'Completed')
               ),
               0
           ) AS funded_amount,
           (
               SELECT PI.Image_URL
               FROM PROJECT_IMAGE PI
               WHERE PI.Project_ID = P.Project_ID
               ORDER BY PI.Image_No
               LIMIT 1
           ) AS cover_image
    FROM PROJECT P
    JOIN FARMLAND F
        ON P.Land_ID = F.Land_ID
    JOIN `USER` U
        ON P.Farmer_ID = U.User_ID
"""

INVEST_SELECT = """
    SELECT I.Investment_ID AS id,
           I.Project_ID,
           P.Title AS project_title,
           I.Investor_ID,
           U.Name AS investor_name,
           I.Amount,
           I.Investment_Date,
           I.Status
    FROM INVESTMENT I
    JOIN PROJECT P
        ON I.Project_ID = P.Project_ID
    JOIN `USER` U
        ON I.Investor_ID = U.User_ID
"""


def resource_values(data):
    return dict(
        resource_type=text(data, "resource_type", 100),
        quantity=decimal(data, "quantity", 3, 12, positive=True),
        estimated_cost=decimal(data, "estimated_cost"),
    )


def image_values(data):
    url = text(data, "image_url", 2048)

    try:
        parsed = urlsplit(url)
    except ValueError:
        raise ApiError("Invalid image URL.")

    if not (
        (parsed.scheme in ("http", "https") and parsed.netloc)
        or (url.startswith("/") and not url.startswith("//"))
    ):
        raise ApiError("Invalid image URL.")

    return dict(
        image_url=url,
        caption=text(data, "caption", 255, False),
    )


def found(row):
    if row is None:
        raise ApiError('Record not found.', 404)
    return row


def money(value):
    return Decimal(value or 0).quantize(Decimal('0.01'))


def project_json(p, detail=False):
    p = dict(p)
    p['land'] = {
        'id': p.pop('land_id'),
        'location': p.pop('location'),
        'area': p.pop('area'),
    }
    p['funded_amount'] = money(p['funded_amount'])
    p['remaining_funding'] = max(
        Decimal('0.00'),
        p['funding_target'] - p['funded_amount'],
    )

    if detail:
        p['images'] = rows("""
            SELECT Image_No, Image_URL, Caption
            FROM PROJECT_IMAGE
            WHERE Project_ID = %s
            ORDER BY Image_No
        """, [p['id']])

        p['resources'] = rows("""
            SELECT Resource_No, Resource_Type, Quantity, Estimated_Cost
            FROM RESOURCE_REQUEST
            WHERE Project_ID = %s
            ORDER BY Resource_No
        """, [p['id']])

    return p


def project_by_id(pid, detail=False):
    query = PROJECT_SELECT + """
        WHERE P.Project_ID = %s
    """
    return project_json(found(one(query, [pid])), detail)


def lock_project(pid, owner=None):
    sql = """
        SELECT Project_ID AS id,
               Farmer_ID,
               Funding_Target,
               Status,
               Start_Date,
               End_Date
        FROM PROJECT
        WHERE Project_ID = %s
    """
    params = [pid]

    if owner is not None:
        sql += " AND Farmer_ID = %s"
        params.append(owner)

    sql += " FOR UPDATE"
    return found(one(sql, params))


def approved_funding(pid):
    result = one("""
        SELECT COALESCE(SUM(Amount), 0) AS total
        FROM INVESTMENT
        WHERE Project_ID = %s
          AND Status IN ('Confirmed', 'Completed')
    """, [pid])

    return money(result['total'])


# F1: Farmlands, projects and resource requests

@never_cache
@require_http_methods(['GET', 'POST'])
@require_auth('farmer')
@endpoint
def farmlands(request):
    uid = request.agrivest_user.pk

    if request.method == 'GET':
        lands = rows("""
            SELECT Land_ID AS id, Location, Area
            FROM FARMLAND
            WHERE Farmer_ID = %s
            ORDER BY Land_ID
        """, [uid])
        return json({'farmlands': lands})

    d = body(request)
    location = text(d, 'location', 255)
    area = decimal(d, 'area', 3, 12, positive=True)

    lid = insert("""
        INSERT INTO FARMLAND (Farmer_ID, Location, Area)
        VALUES (%s, %s, %s)
    """, [uid, location, area])

    return json({
        'farmland': {'id': lid, 'location': location, 'area': area}
    }, 201)


@never_cache
@require_http_methods(['GET', 'POST'])
@require_auth()
@endpoint
def projects(request):
    # F8: Discover projects with optional filters.
    if request.method == 'GET':
        conditions = []
        params = []

        if request.GET.get('mine') == '1':
            if request.agrivest_role != 'farmer':
                raise ApiError('Only farmers own projects.', 403)
            conditions.append('P.Farmer_ID = %s')
            params.append(request.agrivest_user.pk)

        term = request.GET.get('q', '').strip()[:120]

        if term:
            conditions.append("""
                (
                    LOCATE(LOWER(%s), LOWER(P.Title)) > 0
                    OR LOCATE(LOWER(%s), LOWER(P.Description)) > 0
                    OR LOCATE(LOWER(%s), LOWER(F.Location)) > 0
                )
            """)
            params.extend([term] * 3)

        status = request.GET.get('status')

        if status:
            if status not in PROJECT_STATUSES:
                raise ApiError('Invalid project status.')
            conditions.append('P.Status = %s')
            params.append(status)

        query = PROJECT_SELECT

        if conditions:
            query += " WHERE " + " AND ".join(conditions)

        query += """
            ORDER BY P.Project_ID DESC
            LIMIT 100
        """

        return json({'projects': [project_json(p) for p in rows(query, params)]})

    # F1: Create a new project.
    if request.agrivest_role != 'farmer':
        raise ApiError('Only farmers may create projects.', 403)

    d = body(request)
    start, end = day(d, 'start_date'), day(d, 'end_date')
    uid = request.agrivest_user.pk
    lid = integer(d, 'land_id')

    if end < start:
        raise ApiError('End date must be on or after start date.')

    resources, images = d.get('resources', []), d.get('images', [])

    if (
        not isinstance(resources, list)
        or len(resources) > 30
        or not all(isinstance(x, dict) for x in resources)
    ):
        raise ApiError('Invalid resources.')

    if (
        not isinstance(images, list)
        or len(images) > 10
        or not all(isinstance(x, dict) for x in images)
    ):
        raise ApiError('Invalid images.')

    with transaction.atomic():
        # Check that the land belongs to the logged-in farmer.
        found(one("""
            SELECT Land_ID
            FROM FARMLAND
            WHERE Land_ID = %s
              AND Farmer_ID = %s
        """, [lid, uid]))

        pid = insert("""
            INSERT INTO PROJECT (
                Farmer_ID,
                Land_ID,
                Title,
                Description,
                Funding_Target,
                Projected_Profit,
                Start_Date,
                End_Date,
                Status
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        """, [
            uid,
            lid,
            text(d, 'title', 180),
            text(d, 'description', 8000),
            decimal(d, 'funding_target', positive=True),
            decimal(d, 'projected_profit'),
            start,
            end,
            'Seeking Funding',
        ])

        for n, r in enumerate(resources, 1):
            v = resource_values(r)
            execute("""
                INSERT INTO RESOURCE_REQUEST (
                    Project_ID, Resource_No, Resource_Type,
                    Quantity, Estimated_Cost
                )
                VALUES (%s, %s, %s, %s, %s)
            """, [
                pid, n, v['resource_type'],
                v['quantity'], v['estimated_cost'],
            ])

        for n, r in enumerate(images, 1):
            v = image_values(r)
            execute("""
                INSERT INTO PROJECT_IMAGE (
                    Project_ID, Image_No, Image_URL, Caption
                )
                VALUES (%s, %s, %s, %s)
            """, [pid, n, v['image_url'], v['caption']])

        return json({'project': project_by_id(pid, True)}, 201)


@never_cache
@require_http_methods(['GET', 'PATCH'])
@require_auth()
@endpoint
def project_detail(request, project_id):
    if request.method == 'GET':
        return json({'project': project_by_id(project_id, True)})

    if request.agrivest_role != 'farmer':
        raise ApiError('Only the farmer may edit a project.', 403)

    d = body(request)

    with transaction.atomic():
        p = lock_project(project_id, request.agrivest_user.pk)

        if p['status'] == 'Completed':
            raise ApiError('Completed projects cannot be edited.', 409)

        if 'title' in d:
            execute("""
                UPDATE PROJECT
                SET Title = %s
                WHERE Project_ID = %s
            """, [text(d, 'title', 180), project_id])

        if 'description' in d:
            execute("""
                UPDATE PROJECT
                SET Description = %s
                WHERE Project_ID = %s
            """, [text(d, 'description', 8000), project_id])

        return json({'project': project_by_id(project_id, True)})


@never_cache
@require_http_methods(['POST'])
@require_auth('farmer')
@endpoint
def project_resource(request, project_id):
    v = resource_values(body(request))

    with transaction.atomic():
        p = lock_project(project_id, request.agrivest_user.pk)

        if p['status'] == 'Completed':
            raise ApiError('Completed projects cannot be edited.', 409)

        n = one("""
            SELECT COALESCE(MAX(Resource_No), 0) + 1 AS n
            FROM RESOURCE_REQUEST
            WHERE Project_ID = %s
        """, [project_id])['n']

        execute("""
            INSERT INTO RESOURCE_REQUEST (
                Project_ID, Resource_No, Resource_Type,
                Quantity, Estimated_Cost
            )
            VALUES (%s, %s, %s, %s, %s)
        """, [
            project_id, n, v['resource_type'],
            v['quantity'], v['estimated_cost'],
        ])

        return json({'resource': {'resource_no': n, **v}}, 201)


# F2: Investment and crowdfunding

@never_cache
@require_http_methods(['GET', 'POST'])
@require_auth('farmer', 'investor')
@endpoint
def investments(request):
    uid = request.agrivest_user.pk

    if request.method == 'GET':
        condition = (
            'I.Investor_ID = %s'
            if request.agrivest_role == 'investor'
            else 'P.Farmer_ID = %s'
        )
        query = INVEST_SELECT + " WHERE " + condition + """
            ORDER BY I.Investment_ID DESC
            LIMIT 100
        """
        return json({'investments': rows(query, [uid])})

    if request.agrivest_role != 'investor':
        raise ApiError('Only investors can submit investments.', 403)

    d = body(request)
    pid = integer(d, 'project_id')
    amount = decimal(d, 'amount', positive=True)

    with transaction.atomic():
        p = lock_project(pid)

        if (
            p['status'] != 'Seeking Funding'
            or amount > p['funding_target'] - approved_funding(pid)
        ):
            raise ApiError('Project is not seeking this amount of funding.', 409)

        iid = insert("""
            INSERT INTO INVESTMENT (
                Investor_ID, Project_ID, Amount, Status
            )
            VALUES (%s, %s, %s, %s)
        """, [uid, pid, amount, 'Pending'])

        result = one(INVEST_SELECT + """
            WHERE I.Investment_ID = %s
        """, [iid])

        return json({'investment': result}, 201)


@never_cache
@require_http_methods(['POST'])
@require_auth('farmer')
@endpoint
def investment_decision(request, investment_id):
    decision = body(request).get('decision')

    if decision not in ('confirm', 'reject'):
        raise ApiError('decision must be confirm or reject.')

    with transaction.atomic():
        candidate = found(one("""
            SELECT I.Project_ID
            FROM INVESTMENT I
            JOIN PROJECT P
                ON I.Project_ID = P.Project_ID
            WHERE I.Investment_ID = %s
              AND P.Farmer_ID = %s
        """, [investment_id, request.agrivest_user.pk]))

        pid = candidate['project_id']
        p = lock_project(pid, request.agrivest_user.pk)

        r = found(one("""
            SELECT Amount, Status
            FROM INVESTMENT
            WHERE Investment_ID = %s
              AND Project_ID = %s
            FOR UPDATE
        """, [investment_id, pid]))

        if r['status'] != 'Pending':
            raise ApiError('This investment has already been decided.', 409)

        status = 'Rejected'

        if decision == 'confirm':
            total = approved_funding(pid) + r['amount']

            if p['status'] != 'Seeking Funding' or total > p['funding_target']:
                raise ApiError('Confirmation would exceed remaining funding.', 409)

            status = 'Confirmed'

            if total == p['funding_target']:
                execute("""
                    UPDATE PROJECT
                    SET Status = %s
                    WHERE Project_ID = %s
                """, ['Funded', pid])
                p['status'] = 'Funded'

        execute("""
            UPDATE INVESTMENT
            SET Status = %s
            WHERE Investment_ID = %s
        """, [status, investment_id])

        result = one(INVEST_SELECT + """
            WHERE I.Investment_ID = %s
        """, [investment_id])

        return json({'investment': result, 'project_status': p['status']})


# F8: Investor watchlist

@never_cache
@require_http_methods(['GET', 'POST'])
@require_auth('investor')
@endpoint
def watchlist(request):
    uid = request.agrivest_user.pk

    if request.method == 'GET':
        query = PROJECT_SELECT.replace(
            'SELECT P.Project_ID',
            'SELECT W.Added_Date, P.Project_ID',
        ) + """
            JOIN WATCHLIST W
                ON W.Project_ID = P.Project_ID
            WHERE W.Investor_ID = %s
            ORDER BY W.Added_Date DESC
            LIMIT 100
        """
        saved = rows(query, [uid])

        return json({
            'watchlist': [
                {'added_date': p.pop('added_date'), 'project': project_json(p)}
                for p in saved
            ]
        })

    pid = integer(body(request), 'project_id')

    with transaction.atomic():
        # Lock the investor row to serialize duplicate bookmark requests.
        found(one("""
            SELECT User_ID
            FROM INVESTOR
            WHERE User_ID = %s
            FOR UPDATE
        """, [uid]))

        found(one("""
            SELECT Project_ID
            FROM PROJECT
            WHERE Project_ID = %s
        """, [pid]))

        existing = one("""
            SELECT Investor_ID
            FROM WATCHLIST
            WHERE Investor_ID = %s
              AND Project_ID = %s
        """, [uid, pid])

        if existing:
            return json({'project_id': pid, 'bookmarked': True})

        execute("""
            INSERT INTO WATCHLIST (Investor_ID, Project_ID)
            VALUES (%s, %s)
        """, [uid, pid])

        return json({'project_id': pid, 'bookmarked': True}, 201)


@never_cache
@require_http_methods(['DELETE'])
@require_auth('investor')
@endpoint
def watchlist_remove(request, project_id):
    execute("""
        DELETE FROM WATCHLIST
        WHERE Investor_ID = %s
          AND Project_ID = %s
    """, [request.agrivest_user.pk, project_id])

    return json({'project_id': project_id, 'bookmarked': False})


# F6: Investor portfolio

@never_cache
@require_http_methods(['GET'])
@require_auth('investor')
@endpoint
def portfolio(request):
    uid = request.agrivest_user.pk

    data = rows(INVEST_SELECT + """
        WHERE I.Investor_ID = %s
        ORDER BY I.Investment_ID DESC
        LIMIT 100
    """, [uid])

    for r in data:
        result = one("""
            SELECT COALESCE(SUM(Profit_Amount), 0) AS total
            FROM PROFIT_DISTRIBUTION
            WHERE Investment_ID = %s
        """, [r['id']])
        r['profit_received'] = money(result['total'])

    sums = one("""
        SELECT
            COALESCE(
                SUM(CASE
                    WHEN Status IN ('Confirmed', 'Completed') THEN Amount
                    ELSE 0
                END),
                0
            ) AS total_committed,
            COALESCE(
                SUM(CASE
                    WHEN Status = 'Pending' THEN Amount
                    ELSE 0
                END),
                0
            ) AS pending_amount
        FROM INVESTMENT
        WHERE Investor_ID = %s
    """, [uid])

    profit = one("""
        SELECT COALESCE(SUM(D.Profit_Amount), 0) AS total
        FROM PROFIT_DISTRIBUTION D
        JOIN INVESTMENT I
            ON D.Investment_ID = I.Investment_ID
        WHERE I.Investor_ID = %s
    """, [uid])['total']

    return json({
        'investments': data,
        'total_committed': money(sums['total_committed']),
        'pending_amount': money(sums['pending_amount']),
        'total_profit_received': money(profit),
    })


# F1: Add a photo to an existing project.
@never_cache
@require_http_methods(['POST'])
@require_auth('farmer')
@endpoint
def project_image(request, project_id):
    v = image_values(body(request))

    with transaction.atomic():
        p = lock_project(project_id, request.agrivest_user.pk)

        if p['status'] == 'Completed':
            raise ApiError('Completed projects cannot be edited.', 409)

        # An identical link must not create a duplicate image record.
        existing = one("""
            SELECT Image_No, Image_URL, Caption
            FROM PROJECT_IMAGE
            WHERE Project_ID = %s
              AND BINARY Image_URL = %s
            ORDER BY Image_No
            LIMIT 1
        """, [project_id, v['image_url']])

        if existing:
            return json({'image': existing})

        # The project lock serializes image numbering and the image limit.
        info = one("""
            SELECT COUNT(*) AS total,
                   COALESCE(MAX(Image_No), 0) + 1 AS next_no
            FROM PROJECT_IMAGE
            WHERE Project_ID = %s
        """, [project_id])

        if info['total'] >= 10:
            raise ApiError('A project can have at most 10 images.', 409)

        n = info['next_no']
        execute("""
            INSERT INTO PROJECT_IMAGE (
                Project_ID, Image_No, Image_URL, Caption
            )
            VALUES (%s, %s, %s, %s)
        """, [project_id, n, v['image_url'], v['caption']])

        return json({'image': {'image_no': n, **v}}, 201)
