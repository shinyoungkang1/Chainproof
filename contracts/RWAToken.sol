// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

/**
 * RWA (Real World Asset) Token - ERC20 representing tokenized real assets
 * Examples: real estate, commodities, invoices, art
 *
 * Key features:
 * - Mint/burn by authorized issuer (the asset custodian)
 * - Transfer restrictions (for compliance)
 * - Asset metadata on-chain (what real asset backs this token?)
 */
contract RWAToken {
    string public name;
    string public symbol;
    uint8 public decimals = 18;
    uint256 public totalSupply;
    address public issuer;

    // What real-world asset does this token represent?
    string public assetType;        // e.g., "REAL_ESTATE", "COMMODITY", "INVOICE"
    string public assetDescription; // e.g., "123 Main St, Austin TX - Commercial Office"
    uint256 public assetValuation;  // in USD cents (to avoid decimals)

    mapping(address => uint256) public balanceOf;
    mapping(address => mapping(address => uint256)) public allowance;

    // KYC/AML compliance: only verified addresses can hold tokens
    mapping(address => bool) public isVerified;

    event Transfer(address indexed from, address indexed to, uint256 value);
    event Approval(address indexed owner, address indexed spender, uint256 value);
    event Verified(address indexed account, bool status);
    event AssetValuationUpdated(uint256 oldValuation, uint256 newValuation);

    modifier onlyIssuer() {
        require(msg.sender == issuer, "Only issuer");
        _;
    }

    modifier onlyVerified(address account) {
        require(isVerified[account], "Account not KYC verified");
        _;
    }

    constructor(
        string memory _name,
        string memory _symbol,
        string memory _assetType,
        string memory _assetDescription,
        uint256 _assetValuation
    ) {
        name = _name;
        symbol = _symbol;
        assetType = _assetType;
        assetDescription = _assetDescription;
        assetValuation = _assetValuation;
        issuer = msg.sender;
        isVerified[msg.sender] = true;
    }

    function setVerified(address account, bool status) external onlyIssuer {
        isVerified[account] = status;
        emit Verified(account, status);
    }

    function updateValuation(uint256 newValuation) external onlyIssuer {
        emit AssetValuationUpdated(assetValuation, newValuation);
        assetValuation = newValuation;
    }

    function mint(address to, uint256 amount) external onlyIssuer onlyVerified(to) {
        totalSupply += amount;
        balanceOf[to] += amount;
        emit Transfer(address(0), to, amount);
    }

    function burn(uint256 amount) external {
        require(balanceOf[msg.sender] >= amount, "Insufficient balance");
        balanceOf[msg.sender] -= amount;
        totalSupply -= amount;
        emit Transfer(msg.sender, address(0), amount);
    }

    function transfer(address to, uint256 amount) external onlyVerified(to) returns (bool) {
        require(balanceOf[msg.sender] >= amount, "Insufficient balance");
        balanceOf[msg.sender] -= amount;
        balanceOf[to] += amount;
        emit Transfer(msg.sender, to, amount);
        return true;
    }

    function approve(address spender, uint256 amount) external returns (bool) {
        allowance[msg.sender][spender] = amount;
        emit Approval(msg.sender, spender, amount);
        return true;
    }

    function transferFrom(address from, address to, uint256 amount) external onlyVerified(to) returns (bool) {
        require(balanceOf[from] >= amount, "Insufficient balance");
        require(allowance[from][msg.sender] >= amount, "Insufficient allowance");
        allowance[from][msg.sender] -= amount;
        balanceOf[from] -= amount;
        balanceOf[to] += amount;
        emit Transfer(from, to, amount);
        return true;
    }
}
