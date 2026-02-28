// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

/**
 * Decentralized Identity (DID) Registry
 *
 * Why blockchain for identity?
 * - Self-sovereign: user owns their identity, not a corporation
 * - Verifiable: anyone can check claims without calling the issuer
 * - Portable: works across applications, no vendor lock-in
 * - Tamper-proof: claims can't be silently revoked or altered
 *
 * This implements a simplified DID + Verifiable Credentials pattern.
 */
contract IdentityRegistry {
    struct Claim {
        address issuer;      // Who issued this claim (university, gov, employer)
        string claimType;    // "KYC", "ACCREDITED_INVESTOR", "DEGREE", "EMPLOYMENT"
        bytes32 claimHash;   // Hash of the actual claim data (stored off-chain)
        uint256 issuedAt;
        uint256 expiresAt;
        bool revoked;
    }

    // DID document: each address is a DID
    struct DIDDocument {
        address owner;
        string didURI;           // e.g., "did:eth:0x1234..."
        address[] delegates;     // Addresses authorized to act on behalf
        uint256 created;
        uint256 updated;
        bool active;
    }

    mapping(address => DIDDocument) public dids;
    mapping(address => Claim[]) public claims;     // Claims about a subject
    mapping(address => bool) public trustedIssuers; // Recognized claim issuers

    address public admin;

    event DIDRegistered(address indexed owner, string didURI);
    event DIDDeactivated(address indexed owner);
    event ClaimIssued(address indexed subject, address indexed issuer, string claimType);
    event ClaimRevoked(address indexed subject, uint256 indexed claimIndex);

    modifier onlyAdmin() {
        require(msg.sender == admin, "Only admin");
        _;
    }

    constructor() {
        admin = msg.sender;
    }

    // --- DID Management ---

    function registerDID(string calldata didURI) external {
        require(!dids[msg.sender].active, "DID already registered");
        DIDDocument storage doc = dids[msg.sender];
        doc.owner = msg.sender;
        doc.didURI = didURI;
        doc.created = block.timestamp;
        doc.updated = block.timestamp;
        doc.active = true;
        emit DIDRegistered(msg.sender, didURI);
    }

    function addDelegate(address delegate) external {
        require(dids[msg.sender].active, "DID not registered");
        dids[msg.sender].delegates.push(delegate);
        dids[msg.sender].updated = block.timestamp;
    }

    function deactivateDID() external {
        require(dids[msg.sender].active, "DID not active");
        dids[msg.sender].active = false;
        dids[msg.sender].updated = block.timestamp;
        emit DIDDeactivated(msg.sender);
    }

    // --- Verifiable Credentials ---

    function addTrustedIssuer(address issuerAddr) external onlyAdmin {
        trustedIssuers[issuerAddr] = true;
    }

    function issueClaim(
        address subject,
        string calldata claimType,
        bytes32 claimHash,
        uint256 expiresAt
    ) external {
        require(trustedIssuers[msg.sender], "Not a trusted issuer");
        require(dids[subject].active, "Subject DID not active");

        claims[subject].push(Claim({
            issuer: msg.sender,
            claimType: claimType,
            claimHash: claimHash,
            issuedAt: block.timestamp,
            expiresAt: expiresAt,
            revoked: false
        }));

        emit ClaimIssued(subject, msg.sender, claimType);
    }

    function revokeClaim(address subject, uint256 claimIndex) external {
        require(claims[subject][claimIndex].issuer == msg.sender, "Not claim issuer");
        claims[subject][claimIndex].revoked = true;
        emit ClaimRevoked(subject, claimIndex);
    }

    // --- Verification ---

    function verifyClaim(address subject, uint256 claimIndex) external view returns (
        bool valid,
        address issuer,
        string memory claimType,
        uint256 expiresAt
    ) {
        Claim storage c = claims[subject][claimIndex];
        valid = !c.revoked && c.expiresAt > block.timestamp && trustedIssuers[c.issuer];
        return (valid, c.issuer, c.claimType, c.expiresAt);
    }

    function getClaimCount(address subject) external view returns (uint256) {
        return claims[subject].length;
    }
}
