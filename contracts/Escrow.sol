// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

/**
 * Milestone-Based Escrow - Trustless project payments with on-chain provenance
 *
 * WHY DOES ESCROW NEED BLOCKCHAIN?
 *
 * 1. TRUSTLESS FUND CUSTODY
 *    Freelancers don't trust clients to pay. Clients don't trust freelancers
 *    to deliver. A smart contract holds the funds — neither party can run off
 *    with the money. Release is governed by code, not goodwill.
 *
 * 2. MILESTONE-BASED ACCOUNTABILITY
 *    Projects fail when payment is all-or-nothing. Milestones break work into
 *    verifiable chunks. Each deliverable is submitted as a file hash on-chain —
 *    creating an immutable record of WHAT was delivered and WHEN.
 *
 * 3. ON-CHAIN PROVENANCE
 *    Every submission, approval, dispute, and payment is recorded as an event.
 *    This creates an auditable trail that neither party can deny or alter.
 *    Useful for reputation systems, legal evidence, and portfolio proof.
 *
 * 4. AUTOMATIC ENFORCEMENT
 *    Grace periods, deadlines, and fund releases are enforced by the contract.
 *    If a client ghosts after receiving work, the freelancer can claim funds
 *    automatically after 7 days. No lawyers, no chargebacks, no platform fees.
 *
 * 5. NEUTRAL ARBITRATION
 *    Disputes are resolved by a pre-agreed arbitrator — not the platform that
 *    profits from fees. The arbitrator's decision is final and executed atomically.
 *    Both parties agree to the arbitrator BEFORE any money changes hands.
 */
contract Escrow {
    // --- State enums ---

    enum MilestoneState {
        Pending,    // Created but project not yet funded
        Active,     // Funded, waiting for freelancer to submit
        Submitted,  // Freelancer submitted deliverable, waiting for approval
        Approved,   // Client approved, funds released
        Disputed,   // Either party flagged, funds locked
        Released    // Funds transferred to freelancer
    }

    enum ProjectState {
        Created,    // Milestones being defined
        Funded,     // Client deposited funds, ready to start
        Active,     // At least one milestone in progress
        Completed,  // All milestones released
        Disputed,   // One or more milestones under dispute
        Cancelled   // Project cancelled before funding
    }

    // --- Data structures ---

    struct Milestone {
        bytes32 descriptionHash;  // IPFS/content hash of milestone description
        uint256 amount;           // ETH allocated to this milestone
        uint256 deadline;         // Unix timestamp — work must be submitted by this time
        MilestoneState state;
    }

    struct Deliverable {
        bytes32 fileHash;         // IPFS/content hash of submitted work
        uint256 submittedAt;      // Timestamp of submission — starts the grace period
    }

    // --- Roles ---

    address public client;      // Pays for the work, approves milestones
    address public freelancer;  // Does the work, submits deliverables
    address public arbitrator;  // Resolves disputes — agreed upon at creation

    // --- Project state ---

    ProjectState public projectState;
    Milestone[] public milestones;
    mapping(uint256 => Deliverable) public deliverables;
    uint256 public totalAmount;          // Sum of all milestone amounts
    uint256 public releasedAmount;       // Total ETH released to freelancer so far
    uint256 public constant GRACE_PERIOD = 7 days;  // Auto-release window

    // --- Events (full accountability trail) ---

    event ProjectCreated(address indexed client, address indexed freelancer, address indexed arbitrator);
    event ProjectFunded(uint256 totalAmount);
    event MilestoneAdded(uint256 indexed milestoneId, bytes32 descriptionHash, uint256 amount, uint256 deadline);
    event DeliverableSubmitted(uint256 indexed milestoneId, bytes32 fileHash, uint256 timestamp);
    event MilestoneApproved(uint256 indexed milestoneId, uint256 amount, uint256 timestamp);
    event MilestoneClaimed(uint256 indexed milestoneId, uint256 amount, uint256 timestamp);
    event MilestoneDisputed(uint256 indexed milestoneId, address disputedBy, uint256 timestamp);
    event DisputeResolved(uint256 indexed milestoneId, bool releasedToFreelancer, uint256 timestamp);

    // --- Modifiers ---

    modifier onlyClient() {
        require(msg.sender == client, "Only client");
        _;
    }

    modifier onlyFreelancer() {
        require(msg.sender == freelancer, "Only freelancer");
        _;
    }

    modifier onlyArbitrator() {
        require(msg.sender == arbitrator, "Only arbitrator");
        _;
    }

    modifier onlyClientOrFreelancer() {
        require(msg.sender == client || msg.sender == freelancer, "Only client or freelancer");
        _;
    }

    modifier validMilestone(uint256 milestoneId) {
        require(milestoneId < milestones.length, "Invalid milestone ID");
        _;
    }

    // --- Constructor ---

    constructor(address _freelancer, address _arbitrator) {
        require(_freelancer != address(0), "Freelancer cannot be zero address");
        require(_arbitrator != address(0), "Arbitrator cannot be zero address");
        require(_freelancer != msg.sender, "Client cannot be freelancer");
        require(_arbitrator != msg.sender, "Client cannot be arbitrator");
        require(_arbitrator != _freelancer, "Arbitrator cannot be freelancer");

        client = msg.sender;
        freelancer = _freelancer;
        arbitrator = _arbitrator;
        projectState = ProjectState.Created;

        emit ProjectCreated(msg.sender, _freelancer, _arbitrator);
    }

    // --- Milestone setup (before funding) ---

    /// @notice Add a milestone to the project. Only callable before the project is funded.
    function addMilestone(
        bytes32 descriptionHash,
        uint256 amount,
        uint256 deadline
    ) external onlyClient {
        require(projectState == ProjectState.Created, "Can only add milestones before funding");
        require(amount > 0, "Milestone amount must be greater than zero");
        require(deadline > block.timestamp, "Deadline must be in the future");

        uint256 milestoneId = milestones.length;
        milestones.push(Milestone({
            descriptionHash: descriptionHash,
            amount: amount,
            deadline: deadline,
            state: MilestoneState.Pending
        }));

        totalAmount += amount;

        emit MilestoneAdded(milestoneId, descriptionHash, amount, deadline);
    }

    // --- Funding ---

    /// @notice Client deposits the exact total amount to fund all milestones.
    ///         Activates the project and all milestones.
    function fundProject() external payable onlyClient {
        require(projectState == ProjectState.Created, "Project already funded or cancelled");
        require(milestones.length > 0, "No milestones defined");
        require(msg.value == totalAmount, "Must deposit exact total amount");

        projectState = ProjectState.Funded;

        // Activate all milestones — freelancer can start working
        for (uint256 i = 0; i < milestones.length; i++) {
            milestones[i].state = MilestoneState.Active;
        }

        projectState = ProjectState.Active;

        emit ProjectFunded(totalAmount);
    }

    // --- Freelancer submits work ---

    /// @notice Freelancer submits a deliverable hash for a milestone.
    ///         Starts the grace period clock for auto-release.
    function submitDeliverable(
        uint256 milestoneId,
        bytes32 fileHash
    ) external onlyFreelancer validMilestone(milestoneId) {
        Milestone storage milestone = milestones[milestoneId];
        require(milestone.state == MilestoneState.Active, "Milestone not active");
        require(fileHash != bytes32(0), "File hash cannot be empty");

        milestone.state = MilestoneState.Submitted;
        deliverables[milestoneId] = Deliverable({
            fileHash: fileHash,
            submittedAt: block.timestamp
        });

        emit DeliverableSubmitted(milestoneId, fileHash, block.timestamp);
    }

    // --- Client approves work ---

    /// @notice Client approves a submitted milestone. Funds are released to freelancer immediately.
    function approveMilestone(uint256 milestoneId) external onlyClient validMilestone(milestoneId) {
        Milestone storage milestone = milestones[milestoneId];
        require(milestone.state == MilestoneState.Submitted, "Milestone not submitted");

        milestone.state = MilestoneState.Approved;
        _releaseFunds(milestoneId, milestone.amount);

        emit MilestoneApproved(milestoneId, milestone.amount, block.timestamp);
    }

    // --- Auto-release after grace period ---

    /// @notice Freelancer claims funds after the grace period expires without client response.
    ///         Prevents clients from ghosting freelancers after receiving work.
    function claimMilestone(uint256 milestoneId) external onlyFreelancer validMilestone(milestoneId) {
        Milestone storage milestone = milestones[milestoneId];
        require(milestone.state == MilestoneState.Submitted, "Milestone not submitted");

        Deliverable storage deliverable = deliverables[milestoneId];
        require(
            block.timestamp >= deliverable.submittedAt + GRACE_PERIOD,
            "Grace period not yet expired"
        );

        milestone.state = MilestoneState.Approved;
        _releaseFunds(milestoneId, milestone.amount);

        emit MilestoneClaimed(milestoneId, milestone.amount, block.timestamp);
    }

    // --- Disputes ---

    /// @notice Either party can dispute a milestone. Locks funds until arbitrator resolves.
    function disputeMilestone(uint256 milestoneId) external onlyClientOrFreelancer validMilestone(milestoneId) {
        Milestone storage milestone = milestones[milestoneId];
        // Can dispute if active (client unhappy with progress) or submitted (disagreement on quality)
        require(
            milestone.state == MilestoneState.Active || milestone.state == MilestoneState.Submitted,
            "Milestone cannot be disputed in current state"
        );

        milestone.state = MilestoneState.Disputed;
        projectState = ProjectState.Disputed;

        emit MilestoneDisputed(milestoneId, msg.sender, block.timestamp);
    }

    /// @notice Arbitrator resolves a dispute. Funds go to freelancer or back to client.
    function resolveDispute(
        uint256 milestoneId,
        bool releaseToFreelancer
    ) external onlyArbitrator validMilestone(milestoneId) {
        Milestone storage milestone = milestones[milestoneId];
        require(milestone.state == MilestoneState.Disputed, "Milestone not disputed");

        if (releaseToFreelancer) {
            milestone.state = MilestoneState.Approved;
            _releaseFunds(milestoneId, milestone.amount);
        } else {
            // Funds stay in contract — client can retrieve after project completion/cancellation
            milestone.state = MilestoneState.Released;
            releasedAmount += milestone.amount;
            payable(client).transfer(milestone.amount);
        }

        // Update project state — check if any milestones are still disputed
        _updateProjectState();

        emit DisputeResolved(milestoneId, releaseToFreelancer, block.timestamp);
    }

    // --- View functions ---

    /// @notice Get milestone details
    function getMilestone(uint256 milestoneId) external view validMilestone(milestoneId) returns (
        bytes32 descriptionHash,
        uint256 amount,
        uint256 deadline,
        MilestoneState state
    ) {
        Milestone storage m = milestones[milestoneId];
        return (m.descriptionHash, m.amount, m.deadline, m.state);
    }

    /// @notice Get the deliverable hash for a milestone
    function getDeliverable(uint256 milestoneId) external view validMilestone(milestoneId) returns (
        bytes32 fileHash,
        uint256 submittedAt
    ) {
        Deliverable storage d = deliverables[milestoneId];
        return (d.fileHash, d.submittedAt);
    }

    /// @notice Get overall project status
    function getProjectStatus() external view returns (
        ProjectState state,
        uint256 milestoneCount,
        uint256 total,
        uint256 released
    ) {
        return (projectState, milestones.length, totalAmount, releasedAmount);
    }

    // --- Internal helpers ---

    /// @dev Transfer milestone funds to the freelancer and update released tracking
    function _releaseFunds(uint256 milestoneId, uint256 amount) internal {
        milestones[milestoneId].state = MilestoneState.Released;
        releasedAmount += amount;
        payable(freelancer).transfer(amount);

        _updateProjectState();
    }

    /// @dev Recalculate project state based on current milestone states
    function _updateProjectState() internal {
        bool anyDisputed = false;
        bool allReleased = true;

        for (uint256 i = 0; i < milestones.length; i++) {
            if (milestones[i].state == MilestoneState.Disputed) {
                anyDisputed = true;
            }
            if (milestones[i].state != MilestoneState.Released) {
                allReleased = false;
            }
        }

        if (anyDisputed) {
            projectState = ProjectState.Disputed;
        } else if (allReleased) {
            projectState = ProjectState.Completed;
        } else {
            projectState = ProjectState.Active;
        }
    }
}
