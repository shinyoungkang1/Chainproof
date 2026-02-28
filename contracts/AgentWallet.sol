// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

/**
 * AI Agent Wallet - Smart contract wallet controlled by an AI agent
 *
 * WHY DO AI AGENTS NEED BLOCKCHAIN?
 *
 * 1. AUTONOMOUS VALUE TRANSFER
 *    AI agents need to pay for services (APIs, compute, data) and get paid.
 *    Blockchain lets them hold and transfer value WITHOUT a bank account,
 *    WITHOUT human approval for every transaction, and across borders.
 *
 * 2. VERIFIABLE IDENTITY
 *    How do you know you're interacting with a legitimate AI agent, not a
 *    scam? On-chain identity + reputation. The agent's actions (transactions)
 *    are publicly auditable. Trust is earned through history, not claims.
 *
 * 3. COMPOSABILITY
 *    Agent A can call Agent B's contract, which calls a DeFi protocol,
 *    which settles payment — all in one atomic transaction. If any step
 *    fails, everything reverts. No partial failures, no reconciliation.
 *
 * 4. TRUST MINIMIZATION
 *    The agent's spending limits, allowed actions, and permissions are
 *    enforced by code (this contract), not by trusting the AI. The owner
 *    sets rules; the contract enforces them trustlessly.
 *
 * 5. INTEROPERABILITY
 *    Any agent on any chain can interact with any other agent's contract.
 *    No APIs to integrate, no partnerships needed. Permissionless.
 */
contract AgentWallet {
    address public owner;       // Human owner who sets the rules
    address public agent;       // AI agent's signing key
    uint256 public dailyLimit;  // Max ETH the agent can spend per day
    uint256 public spentToday;
    uint256 public lastResetDay;

    // What the agent is allowed to do
    mapping(address => bool) public allowedTargets;  // Contracts the agent can call
    mapping(bytes4 => bool) public allowedFunctions; // Function selectors allowed

    // Audit trail - every agent action is logged
    event AgentAction(
        address indexed target,
        uint256 value,
        bytes data,
        bool success,
        uint256 timestamp
    );
    event DailyLimitUpdated(uint256 oldLimit, uint256 newLimit);
    event TargetAllowed(address indexed target, bool allowed);

    modifier onlyOwner() {
        require(msg.sender == owner, "Only owner");
        _;
    }

    modifier onlyAgent() {
        require(msg.sender == agent, "Only agent");
        _;
    }

    constructor(address _agent, uint256 _dailyLimit) {
        owner = msg.sender;
        agent = _agent;
        dailyLimit = _dailyLimit;
        lastResetDay = block.timestamp / 1 days;
    }

    receive() external payable {}

    // --- Owner controls (the "guardrails") ---

    function setDailyLimit(uint256 newLimit) external onlyOwner {
        emit DailyLimitUpdated(dailyLimit, newLimit);
        dailyLimit = newLimit;
    }

    function setAllowedTarget(address target, bool allowed) external onlyOwner {
        allowedTargets[target] = allowed;
        emit TargetAllowed(target, allowed);
    }

    function setAllowedFunction(bytes4 selector, bool allowed) external onlyOwner {
        allowedFunctions[selector] = allowed;
    }

    function setAgent(address newAgent) external onlyOwner {
        agent = newAgent;
    }

    // Owner can always withdraw
    function withdraw(uint256 amount) external onlyOwner {
        payable(owner).transfer(amount);
    }

    // --- Agent actions (bounded by guardrails) ---

    function execute(
        address target,
        uint256 value,
        bytes calldata data
    ) external onlyAgent returns (bool success, bytes memory result) {
        // Reset daily spending if new day
        uint256 today = block.timestamp / 1 days;
        if (today > lastResetDay) {
            spentToday = 0;
            lastResetDay = today;
        }

        // Enforce spending limit
        require(spentToday + value <= dailyLimit, "Daily limit exceeded");

        // Enforce target allowlist
        require(allowedTargets[target], "Target not allowed");

        // Enforce function allowlist (if calling a contract)
        if (data.length >= 4) {
            bytes4 selector = bytes4(data[:4]);
            require(allowedFunctions[selector], "Function not allowed");
        }

        spentToday += value;

        (success, result) = target.call{value: value}(data);

        emit AgentAction(target, value, data, success, block.timestamp);

        return (success, result);
    }

    function getBalance() external view returns (uint256) {
        return address(this).balance;
    }

    function getRemainingDailyBudget() external view returns (uint256) {
        uint256 today = block.timestamp / 1 days;
        if (today > lastResetDay) {
            return dailyLimit;
        }
        if (dailyLimit > spentToday) {
            return dailyLimit - spentToday;
        }
        return 0;
    }
}
