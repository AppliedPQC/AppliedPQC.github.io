"""Data for the English landing page: one section per area, each with headline
figures, a table and its sources.

The figures above each table are counted from the table's own rows, so a
headline cannot disagree with the rows under it. The full chain list is read
at build time from Post-Quantum Blockchains, whose data is CC BY 4.0.
"""

import json
import urllib.request
import logging

logger = logging.getLogger(__name__)

EF_BN254 = "https://blog.ethereum.org/2026/12/06/bn254-security-warning"
BIP361 = "https://github.com/bitcoin/bips/blob/master/bip-0361.mediawiki"
ECDLP_API = "https://ecdlp.live/api/overview"

CHAINS = [
    dict(name="Bitcoin", st="wait", status="Draft BIPs",
         what="BIP-360 and BIP-361 drafted. Over 34% of bitcoin sits behind an exposed public key. On 7 December "
              "ten developers posted a design for an upgrade: a SHRINCS output type, plus a P-521 option. SHRINCS "
              "became BIP 363 on 15 December."),
    dict(name="Ethereum", st="wait", status="Research, Draft EIPs",
         what="Hash-based signatures aggregated by leanVM. EIP-8483, a post-quantum validator key registry, merged "
              "3 December, and EIP-8530 would replace BLS with XMSS. Draft precompiles now cover ML-DSA (EIP-8051) and, "
              "since 16 December, SLH-DSA (EIP-8538). An ECDSA freeze is still proposed."),
    dict(name="GOAT Network", st="wait", status="Proposal",
         what="Bitcoin L2. Consensus keys moving to ML-DSA-65, bridge to a hash-based STARK verifier."),
    dict(name="Metis", st="wait", status="Devnet",
         what="Ethereum L2. A hybrid rollup with Ziren validity proofs has run on devnet since 11 November 2026; "
              "its sequencer supports ML-DSA, but only the elliptic-curve path is switched on. Testnet planned for Q1 2027."),
    dict(name="Cosmos SDK", st="ok", status="Released code", what="SDK v0.55: opt-in ML-DSA-65 keys. Build on v0.55.2."),
    dict(name="Algorand", st="wait", status="Account signatures only",
         what="Falcon-1024 accounts on mainnet since v5.0.0 (August 2026). "
              "v5.1.2 (14 December) adds ML-DSA account code, switched off. "
              "Consensus and VRF remain Ed25519; PQ VRF targeted for early 2027."),
    dict(name="Zcash", st="ok", status="Mainnet opt-in",
         what="Hash-based transparent spends since NU8 activated on 17 December 2026. The scheme, Bonsai, is "
              "Zcash's own and not a NIST standard; shielded pools are unchanged."),
    dict(name="NEAR", st="wait", status="Account signatures only",
         what="ML-DSA-65 access keys on mainnet since protocol 86 (July 2026). "
              "Block production and validator consensus still Ed25519; hybrid consensus targeted for Q1 2027."),
    dict(name="Sui", st="wait", status="Account signatures only",
         what="ML-DSA-65 account signatures enabled on mainnet 9 December 2026 (protocol 145). "
              "Consensus and zkLogin remain classical."),
    dict(name="Aptos", st="ok", status="Mainnet opt-in",
         what="SLH-DSA-SHA2-128s (FIPS 205) accounts on mainnet since December 2026. Existing accounts can rotate to one."),
    dict(name="QRL", st="ok", status="Mainnet default",
         what="XMSS (hash-based, stateful) signatures by default since 2019. "
              "The longest-running post-quantum mainnet."),
    dict(name="Bittensor", st="ok", status="Mainnet opt-in",
         what="ML-DSA-65 account signatures and original Falcon-512/1024. "
              "Decentralized AI network, top 50 by market cap. "
              "Validators have signed blocks with ML-DSA-44 since 17 December 2026."),
    dict(name="Starknet", st="ok", status="Mainnet opt-in",
         what="Falcon-512 account classes; STARK proofs. "
              "Top 100 L2 on Ethereum."),
]

TLS = [
    dict(who="<strong>Apple</strong> OS 26", ke=("ok", "Default", "X25519MLKEM768"), cert=("none", "—", "")),
    dict(who="<strong>Java</strong> JDK 27", ke=("ok", "Default", "X25519MLKEM768"), cert=("none", "—", "")),
    dict(who="<strong>Cloudflare</strong>", ke=("ok", "Default", "73% of human connections post-quantum encrypted"),
         cert=("sup", "Supported", "ML-DSA to origins since July 2026; first public MTCs early 2027")),
    dict(who="<strong>Windows</strong>", ke=("sup", "Supported", "hybrid, and ML-KEM since October 2026"),
         cert=("sup", "Supported", "ML-DSA, issued by AD CS")),
    dict(who="<strong>Akamai</strong>", ke=("ok", "Default", "client to edge; opt-in to origin"),
         cert=("none", "—", "")),
    dict(who="<strong>Fastly</strong>", ke=("ok", "Default", "client to edge; to origin by default in Compute"),
         cert=("none", "—", "")),
    dict(who="<strong>rustls</strong>", ke=("ok", "Default", "since 0.23.27; servers prefer post-quantum groups since 0.23.49"),
         cert=("ok", "Default", "ML-DSA since 0.23.44, private PKI")),
    dict(who="<strong>Chrome</strong>", ke=("ok", "Default", "hybrid since Chrome 124, ML-KEM since 131"),
         cert=("sup", "Supported", "ML-DSA for private PKI since Chrome 150; public MTC root store phases "
                                   "through Q3 2027")),
    dict(who="<strong>Firefox</strong>", ke=("ok", "Default", "since Firefox 132; 52% of its handshakes"),
         cert=("wait", "Planned", "ML-DSA in Firefox 164, due 26 January 2027; in Nightly now")),
    dict(who="<strong>Let's Encrypt</strong>", ke=("none", "—", ""),
         cert=("wait", "Planned", "Merkle Tree Certificates with ML-DSA-44 on staging since 16 December; "
                                 "production aimed for early February 2027")),
    dict(who="<strong>Go</strong>", ke=("ok", "Default", "X25519MLKEM768 preferred since 1.24"),
         cert=("sup", "Supported", "ML-DSA in 1.27")),
    dict(who="<strong>OpenSSL</strong>", ke=("ok", "Default", "X25519MLKEM768 key share since 3.5"),
         cert=("sup", "Supported", "ML-DSA, SLH-DSA since 3.5")),
    dict(who="<strong>wolfSSL</strong>", ke=("sup", "Supported", "hybrid groups; MLKEM1024X448 added in 5.9.6"),
         cert=("sup", "Supported", "SLH-DSA in 5.9.4, all 12 parameter sets")),
    dict(who="<strong>s2n-tls</strong>", ke=("ok", "Default", "hybrid, in all its default policies since 1.7.17"),
         cert=("none", "—", "")),
    dict(who="<strong>Envoy</strong>", ke=("ok", "Default", "upstream and downstream since 1.40, FIPS builds included"),
         cert=("none", "—", "")),
    dict(who="<strong>LibreSSL</strong>", ke=("ok", "Default", "X25519MLKEM768 preferred since 4.4.0"),
         cert=("none", "—", "")),
    dict(who="<strong>strongSwan</strong>", ke=("sup", "Supported", "ML-KEM in IKEv2"),
         cert=("ok", "Default", "ML-DSA authentication and composites in 6.2.0")),
]

STANDARDS = [
    dict(doc='<a href="https://csrc.nist.gov/pubs/fips/203/final">FIPS 203</a>', alg="ML-KEM",
         kind="Lattice key encapsulation", st="ok", status="Final", year="2024", fips=True),
    dict(doc='<a href="https://csrc.nist.gov/pubs/fips/204/final">FIPS 204</a>', alg="ML-DSA",
         kind="Lattice signatures", st="ok", status="Final", year="2024", fips=True),
    dict(doc='<a href="https://csrc.nist.gov/pubs/fips/205/final">FIPS 205</a>', alg="SLH-DSA",
         kind="Stateless hash-based signatures", st="ok", status="Final", year="2024", fips=True),
    dict(doc="FIPS 206", alg="FN-DSA", kind="Lattice signatures, compact", st="wait",
         status="In development", year="", fips=True),
    dict(doc="FIPS to come", alg="HQC", kind="Code-based key encapsulation", st="wait", status="Selected",
         year="2025", fips=False),
    dict(doc='<a href="https://csrc.nist.gov/pubs/sp/800/208/final">SP 800-208</a>', alg="LMS, XMSS",
         kind="Stateful hash-based signatures", st="ok", status="Final", year="", fips=False),
    dict(doc='<a href="https://csrc.nist.gov/pubs/sp/800/227/final">SP 800-227</a>', alg="ML-KEM and hybrids",
         kind="Key encapsulation practice", st="ok", status="Final", year="2025", fips=False),
    dict(doc='<a href="https://csrc.nist.gov/pubs/sp/800/230/ipd">SP 800-230</a>', alg="SLH-DSA, more sets",
         kind="Stateless signatures for rare use", st="wait", status="Draft", year="2026", fips=False),
]

PROTOCOLS = [
    ("TLS 1.3", '<a href="https://www.rfc-editor.org/rfc/rfc10024.html">RFC 10024</a>, '
                '<a href="https://www.rfc-editor.org/rfc/rfc9954.html">9954</a>, '
                '<a href="https://datatracker.ietf.org/doc/draft-ietf-tls-mldsa/">ML-DSA draft</a>',
     "Hybrid groups such as X25519MLKEM768; ML-DSA certificates are approved and in the RFC Editor queue, after an "
     "appeal was denied on 21 December 2026"),
    ("SSH", '<a href="https://www.rfc-editor.org/rfc/rfc10042.html">RFC 10042</a>',
     "<code>mlkem768x25519-sha256</code>, OpenSSH's default"),
    ("X.509", '<a href="https://www.rfc-editor.org/rfc/rfc9881.html">RFC 9881</a>, '
              '<a href="https://www.rfc-editor.org/rfc/rfc9935.html">9935</a>, '
              '<a href="https://www.rfc-editor.org/rfc/rfc9909.html">9909</a>, '
              '<a href="https://www.rfc-editor.org/rfc/rfc10073.html">10073</a>',
     "ML-DSA, ML-KEM and SLH-DSA certificates, and 18 composites"),
    ("CMS", '<a href="https://www.rfc-editor.org/rfc/rfc9814.html">RFC 9814</a>, '
            '<a href="https://www.rfc-editor.org/rfc/rfc9882.html">9882</a>, '
            '<a href="https://www.rfc-editor.org/rfc/rfc9936.html">9936</a>',
     "S/MIME and code signing"),
    ("IPsec", '<a href="https://www.rfc-editor.org/rfc/rfc9370.html">RFC 9370</a>, '
              '<a href="https://datatracker.ietf.org/doc/draft-ietf-ipsecme-ikev2-mlkem/">ML-KEM draft</a>',
     "Multiple key exchanges, so a KEM too large for IKE_SA_INIT fits alongside a classical one"),
    ("JOSE, COSE", '<a href="https://www.rfc-editor.org/rfc/rfc9964.html">RFC 9964</a>',
     "ML-DSA for tokens and attestations; an SLH-DSA draft was approved on 17 December 2026"),
    ("US national security", '<a href="https://datatracker.ietf.org/doc/draft-becker-cnsa2-tls-profile/">'
                             'CNSA 2.0 profiles</a>',
     "NSA's TLS, SSH, IPsec, PKIX, S/MIME and CMC profiles: ML-KEM-1024 and ML-DSA-87 only"),
    ("OpenPGP", '<a href="https://www.rfc-editor.org/rfc/rfc9980.html">RFC 9980</a>',
     "ML-KEM and ML-DSA composites, and SLH-DSA"),
]

DEADLINES = [
    (2024, False, "FIPS 203, 204 and 205 published"),
    (2026, False, "NIST deprecates elliptic curves below 384 bits, on 30 December. EU: national roadmaps and first "
                  "steps. NSA: move to CNSA 2.0 immediately"),
    (2027, True, "NIST: last year for P-256, Ed25519 and other curves below 384 bits. France, NSA: PQC in new "
                 "products. NIAP stops certifying products that haven't started the transition. Chrome: stops "
                 "trusting ECDSA P-256 CA keys on 15 March. Anthropic, OpenAI: their own migrations done in the "
                 "first half. China: first round of its own algorithm competition ends"),
    (2028, False, "NIST: last year before RSA and larger curves are deprecated. UK: migration plan done"),
    (2030, False, "US high-value systems: PQC key exchange. NSA: equipment without CNSA 2.0 phased out. EU: "
                  "high-risk systems migrated. Australia: classical public-key crypto ends"),
    (2031, False, "US high-value systems: PQC signatures. NSA: CNSA 2.0 algorithms mandated. UK: priority "
                  "migrations done. Canada: high-priority systems migrated. Singapore: critical infrastructure "
                  "migrated"),
    (2032, True, "NIST: planned last year for RSA and every elliptic curve"),
    (2035, False, "US, EU, UK and Canada: migration complete"),
]

SHIPPED = [
    ("Key exchange: on by default", None, [
        "<strong>OpenSSH</strong> 10.0+: <code>mlkem768x25519-sha256</code>",
        "<strong>TLS</strong>: default in Apple OS 26, JDK 27, Chrome, Firefox, Go, OpenSSL 3.5, Envoy 1.40, "
        "Cloudflare and rustls",
        "<strong>Windows</strong> 11 24H2, Server 2025: ML-KEM and ML-DSA in TLS since the October 2026 update",
        "<strong>Akamai</strong>: hybrid by default from client to edge, opt-in to origin",
        "<strong>Fastly</strong>: hybrid from client to edge, and to origins by default in Compute",
        "<strong>Signal</strong>: Kyber-1024 in key agreement, ML-KEM-768 in the ratchet",
        "<strong>WhatsApp</strong>: hybrid in transport; rolling out in end-to-end encryption since December 2026, "
        "one-to-one messages first",
        "<strong>Tailscale</strong> 1.106: ML-KEM-768 added to the WireGuard handshake between updated devices",
        "<strong>Red Hat Enterprise Linux</strong> 10.1: post-quantum key exchange preferred system-wide for TLS and SSH",
    ]),
    ("Libraries", None, [
        "<strong>OpenSSL</strong> 3.5+: ML-KEM, ML-DSA, SLH-DSA; its FIPS 140-3 module has been validated with all three "
        "since November 2026",
        "<strong>Go</strong> 1.24+: <code>crypto/mlkem</code>; 1.27 adds <code>crypto/mldsa</code>",
        "<strong>rustls</strong>: hybrid by default, ML-DSA certificates since 0.23.44",
        "<strong>liboqs</strong> 0.17.0: adds SQIsign, SDitH, QR-UOV and FAEST, and ten security fixes",
        "<strong>strongSwan</strong> 6.2.0: ML-DSA in X.509 and IKEv2 authentication",
        "<strong>Cloud KMS</strong>: ML-KEM keys in AWS KMS, ML-DSA and SLH-DSA signing in Google Cloud KMS",
        "<strong>AWS-LC</strong>: version 4 is FIPS 140-3 validated with ML-KEM and ML-DSA; 5.19.0 adds SLH-DSA code, not yet "
        "an approved service",
        "<strong>libsodium</strong> 1.0.23: ML-DSA-44 and SLH-DSA signatures, beside ML-KEM768 and X-Wing",
        "<strong>wolfSSL</strong> 5.9.6: experimental HQC, and a fix for an ML-KEM timing leak on Cortex-M3",
        "<strong>BoringSSL</strong>: accepts ML-DSA by default when verifying TLS 1.3 peers since 10 December 2026",
        "<strong>Bouncy Castle</strong>: ML-KEM, ML-DSA, SLH-DSA",
    ]),
    ("Authentication: the harder half", "An ML-DSA-44 signature is 2,420 bytes. ECDSA's is 64.", [
        "<strong>Web PKI</strong>: Chrome and Let's Encrypt chose Merkle Tree Certificates; Let's Encrypt has "
        "issued them on staging since 16 December 2026",
        "<strong>Let's Encrypt</strong>: ML-DSA-44 ACME account keys in production since 14 December 2026",
        "<strong>OpenSSH</strong> 10.6: ML-DSA-44 + Ed25519 keys and CAs",
        "<strong>Private PKI</strong>: ML-DSA certificates work today, in Chrome 150+ too; Firefox 164 follows in January 2027",
        "<strong>Android</strong> 17: ML-DSA in verified boot, Keystore and app signing",
    ]),
]

STAGE_CLASS = {"Live": "ok", "Open source": "sup", "Design": "wait", "Planned": "wait"}

DEFI_PQ_INVENTORY = "https://github.com/AppliedPQC/defi-pq-inventory"

# Our own tools; each says how far it has got.
COMING = [
    dict(area="Blockchains", name="Contract check", stage="Live",
         what="Paste a contract or account address on an EVM chain and get its post-quantum risk: the "
              "elliptic-curve and pairing cryptography it relies on, whether its code can change, and "
              "whether the key that controls it is already exposed. It runs in your browser.",
         first="", link="contract-check.html"),
    dict(area="Blockchains", name="DeFi inventory", stage="Open source",
         what="<code>pqinv sweep</code> puts every contract on a chain through the same detectors at one block "
              "and writes a CycloneDX CBOM. <code>pqinv analyze</code> turns a CBOM into findings: the security "
              "margin each algorithm has left, the surface it sits on, who can fix it, and by when.",
         first="", link=DEFI_PQ_INVENTORY),
]

CHECK_CHAINS = [
    dict(id=1, name="Ethereum", explorer="https://etherscan.io/address/",
         rpcs=["https://ethereum-rpc.publicnode.com", "https://eth.drpc.org"]),
    dict(id=1088, name="Metis", explorer="https://andromeda-explorer.metis.io/address/",
         rpcs=["https://metis-rpc.publicnode.com", "https://andromeda.metis.io/?owner=1088"]),
    dict(id=2345, name="GOAT Network", explorer="https://explorer.goat.network/address/",
         rpcs=["https://rpc.goat.network", "https://rpc.ankr.com/goat_mainnet"]),
    dict(id=42161, name="Arbitrum One", explorer="https://arbiscan.io/address/",
         rpcs=["https://arbitrum-one-rpc.publicnode.com", "https://arbitrum.drpc.org"]),
    dict(id=8453, name="Base", explorer="https://basescan.org/address/",
         rpcs=["https://base-rpc.publicnode.com", "https://base.drpc.org"]),
    dict(id=10, name="OP Mainnet", explorer="https://optimistic.etherscan.io/address/",
         rpcs=["https://optimism-rpc.publicnode.com", "https://optimism.drpc.org"]),
    dict(id=137, name="Polygon PoS", explorer="https://polygonscan.com/address/",
         rpcs=["https://polygon-bor-rpc.publicnode.com", "https://polygon.drpc.org"]),
    dict(id=56, name="BNB Smart Chain", explorer="https://bscscan.com/address/",
         rpcs=["https://bsc-rpc.publicnode.com", "https://bsc.drpc.org"]),
]

CHECK_EXAMPLES = [
    ("USDC", 1, "0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48"),
    ("Permit2", 1, "0x000000000022D473030F116dDEE9F6B43aC78BA3"),
    ("Tornado Cash verifier", 1, "0xce172ce1F20EC0B3728c9965470eaf994A03557A"),
]


CRYPTO_READINESS_KIT = "https://github.com/MDGrey33/crypto-readiness-kit"

AGILITY = [
    dict(q="Where do RSA, elliptic curves and SM2 still run?",
         why="Every migration starts with an inventory, recorded as a CBOM: each algorithm, key and certificate, "
             "and what depends on it.",
         now=("Open-source scanners for your own code", "scanners.html"),
         ours=("Contract check", "Live", "contract-check.html")),
    dict(q="What has already moved to post-quantum?",
         why="Defaults changed in 2025 and 2026: most TLS stacks now offer hybrid key exchange, and a few "
             "chains have post-quantum keys.",
         now=("TLS stacks and chains we track", "tls.html"), ours=("DeFi inventory", "Open source", "scanners.html")),
    dict(q="Which connections actually negotiate it?",
         why="Supported is not negotiated. If either side lacks it, the connection falls back to a classical "
             "group, and nothing in the logs says so unless someone checks.",
         now=("Defaults, stack by stack", "tls.html"), ours=None),
    dict(q="What cannot be upgraded?",
         why="Contracts with no upgrade key, appliances, HSMs and firmware that will never get a new algorithm "
             "have to be replaced or walled off.",
         now=("A checklist for what scanners miss", CRYPTO_READINESS_KIT),
         ours=("DeFi inventory", "Open source", "scanners.html")),
    dict(q="When a standard changes, what has to be replaced?",
         why="It already happens: HAWK was withdrawn in July 2026, and in December 2026 the Ethereum "
             "Foundation said BN254 should be treated as insecure. An inventory turns that news into a list "
             "of components.",
         now=("Standards and their status", "#standards"),
         ours=("Contract check", "Live", "contract-check.html")),
    dict(q="Will the upgrade hurt availability?",
         why="An ML-DSA-44 signature is 2,420 bytes; ECDSA's is 64. Handshakes grow, take more CPU, and some "
             "middleboxes drop them.",
         now=("What has shipped, and where", "#shipped"), ours=None),
]


LOOP = [
    dict(stage="Find", sub="RSA, ECC, SM2 in use", title="See every algorithm, key and certificate in use", qs=(0, 1),
         chips=("Source code", "Smart contracts", "Certificates", "Libraries")),
    dict(stage="Verify", sub="ML-KEM really negotiated", title="Check what connections actually negotiate", qs=(2,),
         chips=("TLS endpoints", "Gateways", "Clients")),
    dict(stage="Watch", sub="NIST, IETF, advisories", title="Re-check when a standard or an advisory changes", qs=(4,),
         chips=("NIST", "IETF", "CNSA 2.0", "Advisories")),
    dict(stage="Plan", sub="what cannot move, and the cost", title="Know what cannot move, and what moving costs", qs=(3, 5),
         chips=("Upgrade keys", "Appliances", "Latency", "Bytes")),
]

SURFACES = ("Source code", "Smart contracts", "TLS endpoints", "Libraries", "On-chain keys", "Infrastructure")

# Scanners other people publish, listed in awesome-pqc, for code you can scan yourself today.
TODAY = [
    ("bloriner/plysec", "https://github.com/bloriner/plysec",
     "Repositories in Python, TypeScript, Go, Java and Rust; exports a CycloneDX CBOM"),
    ("cbomkit/cbomkit", "https://github.com/cbomkit/cbomkit",
     "IBM's CBOM toolset, now under PQCA: Java, Python and Go source, plus containers; exports CycloneDX CBOM"),
    ("CBOM Lab", "https://www.cbomlab.com/cbom-generator",
     "Free web tool: scans one domain from the outside, no agent or sign-up; CycloneDX 1.6 CBOM"),
    ("cybrsoldier/quantum-check", "https://github.com/cybrsoldier/quantum-check",
     "Source, compiled Java, .NET and Go, containers and live servers; merges supplier lists into a CycloneDX 1.7 "
     "CBOM and publishes its accuracy test"),
    ("g1mn/pqproof", "https://github.com/g1mn/pqproof",
     "Offline CLI and GitHub Action; checks migration end, writes per-location CBOM with evidence records"),
    ("johnInarti/pqc-readiness-action", "https://github.com/johnInarti/pqc-readiness-action",
     "GitHub Action; a CycloneDX 1.6 CBOM that says what the scan could not see"),
    ("offsetsecurity/cipherhorizon", "https://github.com/offsetsecurity/cipherhorizon",
     "Self-hosted; scans live TLS and SSH endpoints on a schedule, rates each L0 to L4, one CycloneDX 1.7 CBOM"),
    ("qshiftlabs/qshift", "https://github.com/qshiftlabs/qshift",
     "Single-binary scanner for 10 languages, live TLS/SSH, grades against CNSA 2.0; weekly public grading of 183 projects"),
    ("StanimirTenev/qrp-mcp", "https://github.com/StanimirTenev/qrp-mcp",
     "Command line or MCP server; records what it read and what it did not"),
    ("MDGrey33/crypto-readiness-kit", "https://github.com/MDGrey33/crypto-readiness-kit",
     "A checklist for the keys no code scanner reaches: appliances, SSO, backups"),
]

FAQ = [
    ('Where is FN-DSA (Falcon)?',
     "NIST lists FIPS 206 as in development. Implementations follow the round-3 Falcon specification, as Algorand's Falcon-1024 accounts do."),
    ('Does my connection already use post-quantum cryptography?',
     'For key exchange, probably: Chrome, Firefox, Apple OS 26, JDK 27, Go, OpenSSL 3.5, OpenSSH 10 and Cloudflare use a hybrid by default.'),
    ('Should I use a hybrid or post-quantum alone?',
     'BSI and ANSSI say hybrid, NCSC says post-quantum alone, NIST accepts both. For signatures, see RFC 9955.'),
    ('Did the November 2026 lattice attack break ML-KEM?',
     'No. Anthropic reported a quantum algorithm that attacks some Ring- and Module-LWE problems in quasi-polynomial time, but it speeds up only as the ring degree grows; ML-KEM and ML-DSA fix it at 256 and add rank instead. Against ML-KEM-512 and ML-DSA-44 it costs far more than 2<sup>1000</sup> quantum operations, say the <a href="https://cirg.org/statements/1/">cryptographers who reviewed it</a>. They advise keeping the migration going at the highest level you can afford, with hybrids.'),
    ('What did the December 2026 government and AI-company statements say?',
     'On 2 December, <a href="https://www.whitehouse.gov/wp-content/uploads/2026/12/Encryption-Statement.pdf">ONCD, NSA and CISA said</a> that US AI companies had disclosed discoveries affecting some cryptography in use, though not an immediate and widespread threat to it, and NSA told national security systems to move to CNSA 2.0 immediately. The same day nine companies, Amazon, Anthropic, Apple, Cloudflare, Google, Meta, Microsoft, OpenAI and Oracle, <a href="https://www.anthropic.com/news/joint-statement-post-quantum-cryptography">backed the call</a>. On 5 December <a href="https://www.anthropic.com/news/joint-statement-cryptography">Anthropic and OpenAI said</a> the weaknesses lie in the mathematics of some cryptography that protects the internet, do not affect NIST\'s post-quantum standards and are unrelated to the lattice work above. None of these names the algorithms, and the methods are not being published. On 30 December <a href="https://www.nist.gov/news-events/news/2026/12/usg-follow-joint-statement-post-quantum-cryptography">the US government named what to replace first</a>: DSA, Diffie-Hellman groups 22 to 24 and pairing-based cryptography immediately, then prime-field elliptic curves other than P-384 and P-521.'),
    ('Should I move off 256-bit elliptic curves in the meantime?',
     'Yes, to post-quantum cryptography where you can. Where it cannot come before the end of 2027, move to P-384 or P-521 in between: NIST disallows smaller curves after that. On 18 December 2026 <a href="https://www.bsi.bund.de/DE/Service-Navi/Presse/Alle-Meldungen-News/Meldungen/2026/KI-Modelle_Kryptografie_261215.html">BSI advised</a> replacing 256-bit curves with curves of at least 384 bits as a precaution, after AI-assisted advances in cryptanalysis. It sees no acute threat, and says longer keys must not replace or delay the post-quantum move.'),
    ('Is Classic McEliece recommended?',
     'Not for new work, says BSI (October 2026). ML-KEM and FrodoKEM are preferred.'),
    ('Are hash-based signatures safe to deploy?',
     'SLH-DSA, yes. LMS and XMSS are stateful: reusing a key allows forgeries.'),
    ('Does NSA allow SLH-DSA?',
     'Not in national security systems: the CNSA 2.0 FAQ says it is approved for no use there. NSA allows ML-DSA-87 for all signing, and LMS or XMSS, but not HSS or XMSS<sup>MT</sup>, for firmware and software only. NIST, ANSSI, the EU and Canada do approve SLH-DSA, and ANSSI accepts it without a hybrid.'),
    ('When will a quantum computer break RSA?',
     'Nobody knows. The deadlines are planning dates, not forecasts.'),
]


def figures(today):
    """Headline numbers, each counted from the rows it summarises."""
    ke_default = [r for r in TLS if r["ke"][0] == "ok"]
    certs = [r for r in TLS if r["cert"][0] in ("ok", "sup")]
    fips_final = [s for s in STANDARDS if s["fips"] and s["st"] == "ok"]
    ahead = [d for d in DEADLINES if d[0] >= today.year and d[1]]
    return dict(n_tls=len(TLS), n_ke_default=len(ke_default),
                n_certs=len(certs), n_fips_final=len(fips_final),
                n_fips=len([s for s in STANDARDS if s["fips"]]), next_deadline=ahead[0] if ahead else None)


PQB_REPO = "Balance0014/post-quantum-blockchains"
PQB_PATH = "data/chains.json"
PQB = "https://github.com/" + PQB_REPO
PQB_SITE = "https://balance0014.github.io/post-quantum-blockchains/"
PQB_DATA = "https://raw.githubusercontent.com/%s/main/%s" % (PQB_REPO, PQB_PATH)
STAGES = [(5, "Mainnet default", "ok"), (4, "Mainnet opt-in", "sup"), (3, "Testnet", "wait"),
          (2, "Proposal", "wait"), (1, "Research", "none"), (0, "No public work", "none")]
LADDER = [("5", "Mainnet default", "ok"), ("4", "Mainnet opt-in", "sup"), ("3", "Testnet", "wait"),
          ("devnet", "Devnet", "wait"), ("2", "Proposal", "wait"),
          ("1", "Research", "none")]
STATUS_GROUP = {"Devnet": "devnet", "Proposal": "2"}

EXTRA_CHAINS = [
    dict(name="GOAT Network", zh_name="GOAT Network", ticker="", layer="L2", status="Proposal",
         algo=dict(en="None for holders (ML-DSA-65 validator consensus keys, specified)",
                   zh="持币人暂无（验证者共识密钥改用 ML-DSA-65，已有规范）"),
         reviewed="2026-12-22", source="https://hackmd.io/@goatresearch/B1f3PRwFwGx"),
    dict(name="Metis", zh_name="Metis", ticker="METIS", layer="L2", status="Devnet",
         algo=dict(en="None for holders (ML-DSA in the devnet sequencer, switched off)",
                   zh="持币人暂无（开发网排序器支持 ML-DSA，尚未启用）"),
         reviewed="2026-12-23",
         source="https://www.metis.io/blog/the-metis-post-quantum-hybrid-rollup-goes-live-on-devnet"),
]

UPDATED_CHAINS = {
    "Polygon PoS": dict(status="Devnet",
                        algo=dict(en="None for holders yet (ML-DSA-65 verify precompile on devnet; Amoy testnet next)",
                                  zh="持币人暂无（开发网已有 ML-DSA-65 验签预编译；下一步上 Amoy 测试网）"),
                        reviewed="2026-12-23", source="https://polygon.technology/blog/polygon-post-quantum-readiness"),
}


def all_chains():
    """Every chain in Post-Quantum Blockchains with public post-quantum work, with EXTRA_CHAINS added and
    UPDATED_CHAINS applied while the source still rates them below Testnet, ordered by LADDER."""
    try:
        with urllib.request.urlopen(PQB_DATA, timeout=30) as response:
            data = json.load(response)
    except Exception as exc:
        raise SystemExit("could not read %s\n%s" % (PQB_DATA, exc))
    if data.get("schema_version") != 1:
        raise SystemExit("%s changed schema to %r" % (PQB_DATA, data.get("schema_version")))
    labels = {n: (label, st) for n, label, st in STAGES}
    rows = []
    for c in data["chains"]:
        if c["stage"] not in labels or c["stage_label"] != labels[c["stage"]][0]:
            raise SystemExit("%s: stage %r %r is not one of %s" % (c["name"], c["stage"], c["stage_label"], STAGES))
        rows.append(dict(name=c["name"], zh_name=c.get("zh_name") or c["name"], ticker=c.get("ticker") or "",
                         layer=c.get("layer") or "", stage=c["stage"], group=str(c["stage"]),
                         label=labels[c["stage"]][0], algo=c["algo"], rank=c.get("mcap_rank"),
                         reviewed=c["last_reviewed"], source=(c.get("sources") or [None])[0], ours=False))
    reviewed = max(r["reviewed"] for r in rows)
    updated = []
    for r in rows:
        u = UPDATED_CHAINS.get(r["name"])
        if u and r["stage"] < 3:
            g = STATUS_GROUP[u["status"]]
            r.update(was_label=r["label"], was_reviewed=r["reviewed"], stage=int(g) if g.isdigit() else None, group=g,
                     label=u["status"], algo=u["algo"], reviewed=u["reviewed"], source=u["source"], ours=True)
            updated.append(r)
    listed = {r["name"].lower() for r in rows}
    extra = [e for e in EXTRA_CHAINS if e["name"].lower() not in listed]
    for e in extra:
        g = STATUS_GROUP[e["status"]]
        rows.append(dict(e, stage=int(g) if g.isdigit() else None, group=g, label=e["status"], rank=None, ours=True))
    ranked = sorted((r for r in rows if r["rank"]), key=lambda r: (-(r["stage"] or 0), r["rank"]))
    n_all, n_none = len(rows), sum(1 for r in rows if r["stage"] == 0)
    rows = [r for r in rows if r["stage"] != 0]
    order = {key: i for i, (key, _, _) in enumerate(LADDER)}
    st = {key: s for key, _, s in LADDER}
    for r in rows:
        r["st"] = st[r["group"]]
    rows.sort(key=lambda r: (order[r["group"]], r["rank"] or 10 ** 6, r["name"].lower()))
    return dict(rows=rows, stages=[dict(key=key, label=label, count=sum(1 for r in rows if r["group"] == key))
                                   for key, label, _ in LADDER],
                n_mainnet=sum(1 for r in rows if (r["stage"] or 0) >= 4),
                n_default=sum(1 for r in rows if r["stage"] == 5),
                n_ranked=len(ranked), ranked_mainnet=[r for r in ranked if (r["stage"] or 0) >= 4],
                n_all=n_all, n_none=n_none,
                reviewed=reviewed, extra=extra, updated=updated, repo=PQB, site=PQB_SITE)


def fetch_ecdlp_curves():
    """Fetch real-time curve security status from ECDLP.live API.
    
    Returns dict with curves, totalVerifiedBreaks, beaconRound, utcDate.
    Returns None if API is unavailable (graceful degradation).
    """
    try:
        req = urllib.request.Request(ECDLP_API, headers={
            'User-Agent': 'AppliedPQC/1.0 (https://appliedpqc.io)'
        })
        with urllib.request.urlopen(req, timeout=10) as response:
            data = json.load(response)
            curves = data.get("curves", [])
            breached = {b if isinstance(b, str) else b.get("id") or b.get("curveId") or b.get("curve_id")
                        for b in data.get("breachedCanaries", [])}
            production = [dict(c, broken=c.get("id") in breached) for c in curves if c.get("belowProductionLine")]
            solved = [c for c in curves if c.get("totalCurveSolves") and not c.get("belowProductionLine")]
            hardest = max(solved, key=lambda c: c.get("effectiveSecurityBits", 0), default=None)
            return {
                "curves": curves,
                "production": production,
                "n_broken": sum(1 for c in production if c["broken"]),
                "hardest": hardest,
                "solvedToday": sum(c.get("dailySolveCount", 0) for c in curves),
                "totalVerifiedBreaks": data.get("totalVerifiedBreaks", 0),
                "beaconRound": data.get("beacon", {}).get("round", 0),
                "utcDate": data.get("beacon", {}).get("utcDate", ""),
                "breachedCanaries": data.get("breachedCanaries", []),
            }
    except Exception as e:
        logger.warning(f"Failed to fetch ECDLP data: {e}")
        return None
