#!/usr/bin/env python3
"""Test the dashboard adapter integration"""

import sys
import os
import datetime
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'pages'))

from jinja2 import Environment, FileSystemLoader
import dashboard
import dashboard_adapters

# Set up Jinja environment
env = Environment(loader=FileSystemLoader('pages/templates'))

# Test each adapter
print("Testing dashboard adapters...")
print("=" * 60)

# Test chains adapter
chains_dash = dashboard_adapters.chains_to_dashboard()
print(f"\n✓ Chains adapter:")
print(f"  - Total chains: {len(chains_dash['table']['rows'])}")
print(f"  - Stats: {len(chains_dash['stats'])} cards")
print(f"  - Mainnet PQC: {chains_dash['stats'][1]['value']}")

# Test TLS adapter
tls_dash = dashboard_adapters.tls_to_dashboard()
print(f"\n✓ TLS adapter:")
print(f"  - Total stacks: {len(tls_dash['table']['rows'])}")
print(f"  - Stats: {len(tls_dash['stats'])} cards")
print(f"  - Hybrid KE Default: {tls_dash['stats'][1]['value']}")

# Test standards adapter
standards_dash = dashboard_adapters.standards_to_dashboard()
print(f"\n✓ Standards adapter:")
print(f"  - Total standards: {len(standards_dash['table']['rows'])}")
print(f"  - Stats: {len(standards_dash['stats'])} cards")
print(f"  - Final standards: {standards_dash['stats'][1]['value']}")

# Test protocols adapter
protocols_dash = dashboard_adapters.protocols_to_dashboard()
print(f"\n✓ Protocols adapter:")
print(f"  - Total protocols: {len(protocols_dash['table']['rows'])}")
print(f"  - Stats: {len(protocols_dash['stats'])} cards")

print("\n" + "=" * 60)
print("All adapters working correctly!")

# Now test rendering the template
print("\nTesting template rendering...")

# Create a minimal context
today = datetime.date.today()
fig = dashboard.figures(today)
pqb = dashboard.all_chains()

context = {
    'chains_to_dashboard': dashboard_adapters.chains_to_dashboard,
    'tls_to_dashboard': dashboard_adapters.tls_to_dashboard,
    'standards_to_dashboard': dashboard_adapters.standards_to_dashboard,
    'protocols_to_dashboard': dashboard_adapters.protocols_to_dashboard,
    'chains': dashboard.CHAINS,
    'tls': dashboard.TLS,
    'standards_table': dashboard.STANDARDS,
    'protocols': dashboard.PROTOCOLS,
    'fig': fig,
    'pqb': pqb,
    'ecdlp': dashboard.fetch_ecdlp_curves(),
    'today_year': today.year,
    'days_left': max(0, (datetime.date(2031, 1, 1) - today).days),
    'checked': today.strftime("%-d %B %Y"),
    'of': "%(n)d of %(of)d",
    '_': lambda x: x,
    'p': '',
    # Add other required variables
    'deadlines': dashboard.DEADLINES,
    'shipped': dashboard.SHIPPED,
    'coming': dashboard.COMING,
    'today': dashboard.TODAY,
    'faq': dashboard.FAQ,
    'agility': dashboard.AGILITY,
    'stages': dashboard.LOOP,
    'surfaces': dashboard.SURFACES,
    'stage_class': dashboard.STAGE_CLASS,
    'check_chains': dashboard.CHECK_CHAINS,
    'check_examples': dashboard.CHECK_EXAMPLES,
}

try:
    template = env.get_template('dashboard.html')
    html = template.render(**context)
    print(f"✓ Template rendered successfully!")
    print(f"  - HTML length: {len(html)} characters")
    
    # Check for dashboard sections
    checks = [
        ('blockchain-pqc-status', 'Blockchain dashboard'),
        ('tls-pqc-support', 'TLS dashboard'),
        ('nist-pqc-standards', 'Standards dashboard'),
        ('stat-card', 'Stat cards'),
        ('data-table', 'Data tables'),
    ]
    
    print("\nContent checks:")
    for search_term, description in checks:
        if search_term in html:
            print(f"  ✓ {description}")
        else:
            print(f"  ✗ {description} NOT found")
            
except Exception as e:
    print(f"\n✗ Error rendering template: {e}")
    import traceback
    traceback.print_exc()
