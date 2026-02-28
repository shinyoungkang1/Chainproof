// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

/**
 * Accountability Tracker - SLA event timestamping on-chain
 *
 * WHY DOES SLA ACCOUNTABILITY NEED BLOCKCHAIN?
 *
 * 1. IMMUTABLE TIMESTAMPS
 *    When a customer says "you took 3 days to respond" and the vendor says
 *    "we responded in 2 hours," who's right? On-chain timestamps are set
 *    by the blockchain itself. Neither party can alter them after the fact.
 *    The block timestamp IS the record. No disputes, no doctored logs.
 *
 * 2. NEITHER SIDE CAN ALTER RECORDS
 *    Traditional SLA tracking lives in the vendor's system. The vendor
 *    controls the database, the logs, the dashboards. If they miss an SLA,
 *    they can quietly adjust timestamps or delete incidents. Blockchain
 *    eliminates this — once an event is recorded, it's permanent.
 *
 * 3. PUBLIC VERIFICATION BUILDS TRUST
 *    Any third party (auditors, regulators, prospective customers) can
 *    independently verify SLA compliance by reading the contract directly.
 *    No need to trust either party's self-reported metrics. The proof is
 *    on-chain, publicly readable, and cryptographically secured.
 *
 * 4. AUTOMATED COMPLIANCE CHECKING
 *    SLA limits are defined on-chain. Compliance is calculated from real
 *    event timestamps by deterministic contract logic — not by a human
 *    reading spreadsheets. The math is transparent and auditable.
 *
 * 5. ACCOUNTABILITY AS A COMPETITIVE ADVANTAGE
 *    A vendor that puts SLA tracking on-chain is saying: "We stand behind
 *    our service levels so strongly that we'll let an immutable ledger
 *    judge us." That's a trust signal no marketing deck can match.
 */
contract AccountabilityTracker {
    // --- Data structures ---

    struct TicketEvent {
        string eventType;    // e.g. "ticket_created", "assigned", "response_sent", "resolved", "escalated"
        bytes32 eventHash;   // Hash of off-chain event data for integrity verification
        uint256 timestamp;   // Block timestamp when event was recorded
        address reporter;    // Address that submitted this event
    }

    struct SLAConfig {
        uint256 responseTimeLimit;    // Max seconds allowed between ticket_created and response_sent
        uint256 resolutionTimeLimit;  // Max seconds allowed between ticket_created and resolved
    }

    string public companyName;
    address public owner;
    SLAConfig public slaConfig;

    // WHY mapping(address => bool) instead of an array?
    // O(1) lookup for authorization checks on every recordEvent call.
    // We don't need to iterate reporters — we just need to know if a given address is authorized.
    mapping(address => bool) public authorizedReporters;

    // WHY internal with getter functions instead of public?
    // Solidity can't auto-generate getters for mappings to dynamic arrays of structs.
    // Explicit getters give us control over return format and bounds checking.
    mapping(string => TicketEvent[]) internal ticketEvents;

    // --- Events (for off-chain indexing) ---

    event TrackerCreated(string companyName, address owner, uint256 timestamp);
    event EventRecorded(string ticketId, string eventType, bytes32 eventHash, address reporter, uint256 timestamp);
    event ReporterAdded(address reporter);
    event ReporterRemoved(address reporter);
    event SLAConfigUpdated(uint256 responseTimeLimit, uint256 resolutionTimeLimit);

    // --- Modifiers ---

    modifier onlyOwner() {
        require(msg.sender == owner, "Only owner");
        _;
    }

    modifier onlyReporter() {
        require(authorizedReporters[msg.sender], "Not authorized reporter");
        _;
    }

    // --- Constructor ---

    constructor(
        string memory _companyName,
        uint256 _responseTimeLimit,
        uint256 _resolutionTimeLimit
    ) {
        owner = msg.sender;
        companyName = _companyName;
        slaConfig = SLAConfig(_responseTimeLimit, _resolutionTimeLimit);

        // Owner is automatically an authorized reporter
        authorizedReporters[msg.sender] = true;

        emit TrackerCreated(_companyName, msg.sender, block.timestamp);
    }

    // --- Owner controls ---

    function addReporter(address reporter) external onlyOwner {
        require(reporter != address(0), "Invalid address");
        require(!authorizedReporters[reporter], "Already authorized");
        authorizedReporters[reporter] = true;
        emit ReporterAdded(reporter);
    }

    function removeReporter(address reporter) external onlyOwner {
        require(reporter != owner, "Cannot remove owner");
        require(authorizedReporters[reporter], "Not authorized");
        authorizedReporters[reporter] = false;
        emit ReporterRemoved(reporter);
    }

    function updateSLAConfig(
        uint256 _responseTimeLimit,
        uint256 _resolutionTimeLimit
    ) external onlyOwner {
        slaConfig = SLAConfig(_responseTimeLimit, _resolutionTimeLimit);
        emit SLAConfigUpdated(_responseTimeLimit, _resolutionTimeLimit);
    }

    // --- Reporter actions ---

    function recordEvent(
        string calldata ticketId,
        string calldata eventType,
        bytes32 eventHash
    ) external onlyReporter {
        TicketEvent memory newEvent = TicketEvent({
            eventType: eventType,
            eventHash: eventHash,
            timestamp: block.timestamp,
            reporter: msg.sender
        });

        ticketEvents[ticketId].push(newEvent);

        emit EventRecorded(ticketId, eventType, eventHash, msg.sender, block.timestamp);
    }

    // --- Public read functions (anyone can verify) ---

    function getTicketEvents(string calldata ticketId) external view returns (TicketEvent[] memory) {
        return ticketEvents[ticketId];
    }

    function getTicketEventCount(string calldata ticketId) external view returns (uint256) {
        return ticketEvents[ticketId].length;
    }

    function getTicketEvent(string calldata ticketId, uint256 index) external view returns (TicketEvent memory) {
        require(index < ticketEvents[ticketId].length, "Index out of bounds");
        return ticketEvents[ticketId][index];
    }

    /**
     * Check SLA compliance for a ticket by scanning its event history.
     *
     * WHY scan events instead of storing timestamps per ticket?
     * Flexibility. Event types may evolve, and multiple response_sent or
     * resolved events could exist (e.g., reopened tickets). Scanning gives
     * us the first occurrence, which is what SLA measurement needs.
     *
     * Returns:
     *   responded       - whether a response_sent event exists
     *   resolved        - whether a resolved event exists
     *   responseTime    - seconds between ticket_created and first response_sent (0 if not responded)
     *   resolutionTime  - seconds between ticket_created and first resolved (0 if not resolved)
     *   responseCompliant   - true if responseTime <= responseTimeLimit (or not yet responded)
     *   resolutionCompliant - true if resolutionTime <= resolutionTimeLimit (or not yet resolved)
     */
    function checkSLACompliance(string calldata ticketId)
        external
        view
        returns (
            bool responded,
            bool resolved,
            uint256 responseTime,
            uint256 resolutionTime,
            bool responseCompliant,
            bool resolutionCompliant
        )
    {
        TicketEvent[] storage events = ticketEvents[ticketId];
        require(events.length > 0, "No events for ticket");

        uint256 createdAt = 0;
        uint256 respondedAt = 0;
        uint256 resolvedAt = 0;

        // WHY keccak256 comparison instead of string comparison?
        // Solidity has no native string equality. keccak256 is the standard
        // and gas-efficient approach for comparing strings on-chain.
        bytes32 createdHash = keccak256("ticket_created");
        bytes32 responseHash = keccak256("response_sent");
        bytes32 resolvedHash = keccak256("resolved");

        for (uint256 i = 0; i < events.length; i++) {
            bytes32 typeHash = keccak256(bytes(events[i].eventType));

            if (typeHash == createdHash && createdAt == 0) {
                createdAt = events[i].timestamp;
            } else if (typeHash == responseHash && respondedAt == 0) {
                respondedAt = events[i].timestamp;
            } else if (typeHash == resolvedHash && resolvedAt == 0) {
                resolvedAt = events[i].timestamp;
            }
        }

        // Calculate response metrics
        if (respondedAt > 0 && createdAt > 0) {
            responded = true;
            responseTime = respondedAt - createdAt;
            responseCompliant = responseTime <= slaConfig.responseTimeLimit;
        } else {
            // Not yet responded — compliant until proven otherwise
            responseCompliant = true;
        }

        // Calculate resolution metrics
        if (resolvedAt > 0 && createdAt > 0) {
            resolved = true;
            resolutionTime = resolvedAt - createdAt;
            resolutionCompliant = resolutionTime <= slaConfig.resolutionTimeLimit;
        } else {
            // Not yet resolved — compliant until proven otherwise
            resolutionCompliant = true;
        }
    }
}
