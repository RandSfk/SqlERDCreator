import sys
from sqlalchemy import create_engine, inspect
from graphviz import Digraph

def generate_er_diagram(db_url, output_path='er_diagram', img_format='png', rankdir='LR'):
    engine = create_engine(db_url)
    inspector = inspect(engine)

    tables = inspector.get_table_names()
    if not tables:
        raise RuntimeError("Tidak ada table di database / koneksi gagal.")

    dot = Digraph(comment='ER Diagram', format=img_format)
    dot.attr('graph', rankdir=rankdir)
    dot.attr('node', shape='record', fontname='Helvetica')

    # buat node untuk tiap table
    for t in tables:
        cols = inspector.get_columns(t)
        pk_info = inspector.get_pk_constraint(t)
        pk_cols = pk_info.get('constrained_columns') or []
        # buat baris kolom dengan label (PK) / (FK)
        col_lines = []
        # kumpulkan foreign key columns untuk penandaan cepat
        fk_cols = set()
        for fk in inspector.get_foreign_keys(t):
            for c in (fk.get('constrained_columns') or []):
                fk_cols.add(c)
        for c in cols:
            cname = c['name']
            ctype = str(c.get('type'))
            tag = []
            if cname in pk_cols:
                tag.append('PK')
            if cname in fk_cols:
                tag.append('FK')
            tagstr = ' (' + ','.join(tag) + ')' if tag else ''
            # gunakan \l untuk line-left in graphviz record label
            col_lines.append(f"{cname}: {ctype}{tagstr}\\l")
        label = "{" + t + "|" + "".join(col_lines) + "}"
        dot.node(t, label=label)

    # buat edges berdasarkan foreign keys
    for t in tables:
        fks = inspector.get_foreign_keys(t)
        for fk in fks:
            referred_table = fk.get('referred_table')
            if not referred_table:
                continue
            # label edge dengan kolom -> kolom_ref (opsional)
            constrained = fk.get('constrained_columns') or []
            referred_cols = fk.get('referred_columns') or []
            if constrained and referred_cols:
                lbl = ','.join(f"{a}->{b}" for a,b in zip(constrained, referred_cols))
            elif constrained:
                lbl = ','.join(constrained)
            else:
                lbl = ''
            # arah: dari child (t) ke parent (referred_table)
            dot.edge(t, referred_table, label=lbl, fontsize="10")

    # render
    outfile = dot.render(filename=output_path, cleanup=True)
    return outfile

def main():
    if len(sys.argv) < 2:
        print("Usage: python generate_er.py \"mysql+pymysql://user:pass@host:3306/dbname\" [output_filename_without_ext]")
        sys.exit(1)
    db_url = sys.argv[1]
    output = sys.argv[2] if len(sys.argv) >= 3 else "er_diagram"
    try:
        out = generate_er_diagram(db_url, output_path=output, img_format='png')
        print("Selesai. File dihasilkan:", out)
    except Exception as e:
        print("Gagal:", e)

if __name__ == '__main__':
    main()
