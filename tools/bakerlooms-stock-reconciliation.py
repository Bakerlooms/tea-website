"""Private read-only stock reconciliation and history export helpers."""
import csv, io

SUMMARY_SQL="""WITH movements AS (
 SELECT movement_id, previous_sequence, before_units, after_units,
 LAG(movement_id,1,0) OVER (ORDER BY movement_id) AS expected_sequence,
 LAG(after_units,1,0) OVER (ORDER BY movement_id) AS expected_before
 FROM inventory_movements WHERE sku='BL-CTC-250')
 SELECT COUNT(*) AS movements,
 COALESCE(SUM(CASE WHEN previous_sequence<>expected_sequence OR before_units<>expected_before THEN 1 ELSE 0 END),0) AS discontinuities,
 (SELECT after_units FROM inventory_movements WHERE sku='BL-CTC-250' ORDER BY movement_id DESC LIMIT 1) AS balance
 FROM movements"""
HISTORY_SQL="SELECT movement_id,created_at,reason,quantity,before_units,after_units FROM inventory_movements WHERE sku='BL-CTC-250' ORDER BY movement_id DESC LIMIT 1001"

def summary(query):
    rows=query(SUMMARY_SQL)
    if len(rows)!=1: raise RuntimeError('Unexpected reconciliation result')
    return rows[0]

def export(query, timestamp):
    rows=query(HISTORY_SQL)
    if len(rows)>1000: raise ValueError('Export exceeds 1000 movements; use a private database backup for full history.')
    out=io.StringIO(newline=''); w=csv.writer(out)
    w.writerow(['movement_id','received_IST','reason','quantity','before_units','after_units'])
    for r in rows:
        reason=r['reason']
        if reason not in ('count','receipt','offline_sale','damage','other_removal'):raise ValueError('Unexpected movement reason')
        # All exported fields are fixed enums, formatted dates, or integers.
        vals=[r[k] for k in ('movement_id','quantity','before_units','after_units')]
        if any(type(x) is not int or x<0 for x in vals):raise ValueError('Invalid movement values')
        stamp=timestamp(r['created_at'])
        if not stamp or stamp[0] not in '0123456789' or 'unparsed' in stamp:raise ValueError('Invalid movement timestamp')
        w.writerow([vals[0],stamp,reason,*vals[1:]])
    return out.getvalue()
