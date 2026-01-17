from db import get_connection


def fetch_clients_for_task(start_index, end_index):
    """
    Fetch clients and their investments for a given range.
    """
    conn = get_connection()
    cur = conn.cursor()

    query = """
        SELECT
            c.client_id,
            c.first_name,
            c.last_name,
            c.email,
            c.phone_number,
            c.city,
            c.state,

            ci.amount_invested,
            ci.units_allocated,
            ci.investment_date,

            p.plan_name,
            p.plan_type,

            s.scheme_name,
            s.scheme_category,

            f.fund_name,
            f.fund_house,
            f.fund_type

        FROM clients c
        JOIN client_investments ci ON ci.client_id = c.client_id
        JOIN investment_plans p ON p.plan_id = ci.plan_id
        JOIN schemes s ON s.scheme_id = ci.scheme_id
        JOIN funds f ON f.fund_id = ci.fund_id

        ORDER BY c.created_at
        OFFSET %s
        LIMIT %s;
    """

    limit = end_index - start_index + 1

    cur.execute(query, (start_index - 1, limit))
    rows = cur.fetchall()

    cur.close()
    conn.close()

    return rows


def group_data(rows):
    clients = {}

    for r in rows:
        client_id = r[0]

        if client_id not in clients:
            clients[client_id] = {
                "client": {
                    "client_id": r[0],
                    "first_name": r[1],
                    "last_name": r[2],
                    "email": r[3],
                    "phone": r[4],
                    "city": r[5],
                    "state": r[6],
                },
                "investments": []
            }

        clients[client_id]["investments"].append({
            "amount_invested": r[7],
            "units_allocated": r[8],
            "investment_date": r[9],
            "plan_name": r[10],
            "plan_type": r[11],
            "scheme_name": r[12],
            "scheme_category": r[13],
            "fund_name": r[14],
            "fund_house": r[15],
            "fund_type": r[16],
        })

    return clients
