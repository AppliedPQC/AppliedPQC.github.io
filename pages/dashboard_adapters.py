"""Data adapters for converting existing dashboard data to the generic dashboard component format.

Each adapter takes the raw data structure and returns a dictionary that matches
the _dashboard_card.html template's expected format.
"""

from dashboard import CHAINS, TLS, STANDARDS, PROTOCOLS


def chains_to_dashboard(chains_data=None):
    """Convert CHAINS data to dashboard component format.
    
    Args:
        chains_data: List of chain dicts (defaults to dashboard.CHAINS)
    
    Returns:
        Dict with id, label, title, stats, table, source keys
    """
    if chains_data is None:
        chains_data = CHAINS
    
    # Calculate stats
    total = len(chains_data)
    mainnet_pqc = sum(1 for c in chains_data if c['st'] == 'ok')
    account_only = sum(1 for c in chains_data if 'Account' in c.get('status', ''))
    draft_research = sum(1 for c in chains_data if c['st'] == 'wait')
    
    # Build table rows
    rows = []
    for chain in chains_data:
        # Determine row class based on status
        if chain['st'] == 'ok':
            row_class = 'safe'
        elif 'Draft' in chain.get('status', '') or 'Research' in chain.get('status', ''):
            row_class = 'warning'
        else:
            row_class = 'danger'
        
        rows.append({
            'class': row_class,
            'cells': [
                chain['name'],
                chain['status'],
                chain['what'],
                chain.get('layer', 'L1')
            ]
        })
    
    return {
        'id': 'blockchain-pqc-status',
        'label': 'Blockchain PQC Migration',
        'title': 'Post-Quantum Readiness Across Blockchains',
        'subtitle': 'Real-time status of post-quantum cryptography adoption across major blockchain networks',
        'stats': [
            {'value': total, 'label': 'Chains Tracked', 'class': 'info'},
            {'value': mainnet_pqc, 'label': 'Mainnet PQC', 'class': 'success'},
            {'value': account_only, 'label': 'Account-Only Signatures', 'class': 'warning'},
            {'value': draft_research, 'label': 'In Development', 'class': 'info'},
        ],
        'table': {
            'headers': ['Chain', 'Status', "What's Live", 'Layer'],
            'rows': rows
        },
        'source': {
            'name': 'Post-Quantum Blockchains',
            'url': 'https://balance0014.github.io/post-quantum-blockchains/',
            'updated': 'Daily'
        },
        'more_url': 'blockchains.html'
    }


def tls_to_dashboard(tls_data=None):
    """Convert TLS data to dashboard component format.
    
    Args:
        tls_data: List of TLS stack dicts (defaults to dashboard.TLS)
    
    Returns:
        Dict with id, label, title, stats, table, source keys
    """
    if tls_data is None:
        tls_data = TLS
    
    # Calculate stats
    total = len(tls_data)
    ke_default = sum(1 for t in tls_data if t['ke'][0] == 'ok')
    ke_supported = sum(1 for t in tls_data if t['ke'][0] == 'sup')
    cert_pq = sum(1 for t in tls_data if t['cert'][0] in ('ok', 'sup'))
    
    # Build table rows
    rows = []
    for stack in tls_data:
        # Determine row class based on key exchange status
        ke_status = stack['ke'][0]
        if ke_status == 'ok':
            row_class = 'safe'
        elif ke_status == 'sup':
            row_class = 'warning'
        else:
            row_class = 'danger'
        
        rows.append({
            'class': row_class,
            'cells': [
                stack['who'],
                stack['ke'][1],  # ke status text
                stack['ke'][2],  # ke details
                stack['cert'][1],  # cert status text
                stack['cert'][2],  # cert details
            ]
        })
    
    return {
        'id': 'tls-pqc-support',
        'label': 'TLS PQC Support',
        'title': 'Post-Quantum TLS Adoption Across Stacks',
        'subtitle': 'Hybrid key exchange and post-quantum certificate support in major TLS implementations',
        'stats': [
            {'value': total, 'label': 'TLS Stacks Tracked', 'class': 'info'},
            {'value': ke_default, 'label': 'Hybrid KE Default', 'class': 'success'},
            {'value': ke_supported, 'label': 'Hybrid KE Supported', 'class': 'warning'},
            {'value': cert_pq, 'label': 'PQ Certificates', 'class': 'success'},
        ],
        'table': {
            'headers': ['Stack', 'Key Exchange', 'Details', 'Certificates', 'Details'],
            'rows': rows
        },
        'source': {
            'name': 'AppliedPQC TLS Tracking',
            'url': 'https://appliedpqc.io/tls.html',
            'updated': 'Weekly'
        },
        'more_url': 'tls.html'
    }


def standards_to_dashboard(standards_data=None):
    """Convert STANDARDS data to dashboard component format.
    
    Args:
        standards_data: List of standard dicts (defaults to dashboard.STANDARDS)
    
    Returns:
        Dict with id, label, title, stats, table, source keys
    """
    if standards_data is None:
        standards_data = STANDARDS
    
    # Calculate stats
    total = len(standards_data)
    final = sum(1 for s in standards_data if s['st'] == 'ok')
    in_dev = sum(1 for s in standards_data if s['st'] == 'wait')
    fips_final = sum(1 for s in standards_data if s.get('fips') and s['st'] == 'ok')
    
    # Build table rows
    rows = []
    for standard in standards_data:
        # Determine row class based on status
        if standard['st'] == 'ok':
            row_class = 'safe'
        else:
            row_class = 'warning'
        
        rows.append({
            'class': row_class,
            'cells': [
                standard['doc'],
                standard['alg'],
                standard['kind'],
                standard['status'],
                standard.get('year', '')
            ]
        })
    
    return {
        'id': 'nist-pqc-standards',
        'label': 'NIST PQC Standards',
        'title': 'Post-Quantum Cryptography Standards Status',
        'subtitle': 'NIST standardization progress for post-quantum cryptographic algorithms',
        'stats': [
            {'value': total, 'label': 'Total Standards', 'class': 'info'},
            {'value': final, 'label': 'Final Standards', 'class': 'success'},
            {'value': in_dev, 'label': 'In Development', 'class': 'warning'},
            {'value': fips_final, 'label': 'FIPS Final', 'class': 'success'},
        ],
        'table': {
            'headers': ['Standard', 'Algorithm', 'Type', 'Status', 'Year'],
            'rows': rows
        },
        'source': {
            'name': 'NIST Post-Quantum Cryptography',
            'url': 'https://csrc.nist.gov/Projects/post-quantum-cryptography',
            'updated': 'As published'
        },
        'more_url': '#standards'
    }


def protocols_to_dashboard(protocols_data=None):
    """Convert PROTOCOLS data to dashboard component format.
    
    Args:
        protocols_data: List of protocol tuples (defaults to dashboard.PROTOCOLS)
    
    Returns:
        Dict with id, label, title, stats, table, source keys
    """
    if protocols_data is None:
        protocols_data = PROTOCOLS
    
    # Calculate stats
    total = len(protocols_data)
    
    # Build table rows
    rows = []
    for protocol, rfc, description in protocols_data:
        rows.append({
            'class': '',
            'cells': [
                protocol,
                rfc,
                description
            ]
        })
    
    return {
        'id': 'pqc-protocols',
        'label': 'PQC Protocols',
        'title': 'Post-Quantum Protocol Specifications',
        'subtitle': 'RFCs and drafts defining post-quantum cryptography in network protocols',
        'stats': [
            {'value': total, 'label': 'Protocol Specs', 'class': 'info'},
        ],
        'table': {
            'headers': ['Protocol', 'Specification', 'What It Adds'],
            'rows': rows
        },
        'source': {
            'name': 'IETF & AppliedPQC',
            'url': 'https://appliedpqc.io/',
            'updated': 'As published'
        },
        'more_url': None
    }
