# Technical Reality: Storage Limits, Hashing, and Deduplication

## Files Do NOT Go on Blockchain

Only the hash (32 bytes) goes on-chain. The file stays off-chain.

| What | Where it lives | Cost |
|------|---------------|------|
| Original file (video, doc, audio) | AWS S3, IPFS, Arweave, user's server | Normal cloud costs |
| SHA-256 hash (32 bytes) | Blockchain (Base L2) | ~$0.001 |
| Perceptual hash (fingerprint) | Blockchain or off-chain DB | ~$0.001 |
| Metadata (format, size, creator) | Blockchain | ~$0.001 |

## Storage Costs on Blockchain

| Chain | Cost per KB | Cost per MB | Can store files? |
|-------|-----------|-----------|-----------------|
| Ethereum L1 | $5-50 | $5,000-50,000 | NO |
| Base L2 | $0.01 | $10 | NO |
| IPFS | Free | Free | Yes (not permanent) |
| Arweave | $0.005 | $5 | Yes (permanent) |

## Two Types of Hashing

### Exact Hash (SHA-256)
- Same file → same hash, always
- Change 1 byte → completely different hash
- Catches: exact copies, bit-for-bit duplicates
- Misses: re-encoded, cropped, filtered copies

### Perceptual Hash (content fingerprint)
- Based on CONTENT, not bytes
- Image: pHash, dHash (visual similarity)
- Audio: Chromaprint/AcoustID (Shazam-like)
- Video: frame-by-frame perceptual hashing
- Text: embedding vectors, cosine similarity
- Catches: crops, re-encodes, filters, format changes
- Run off-chain (too heavy for blockchain), store result on-chain

## Deduplication + Original Creator Gets Paid

### Registration
1. Creator uploads content
2. Compute SHA-256 (exact hash)
3. Compute perceptual hash (content fingerprint)
4. Store both on-chain with creator identity + timestamp
5. Store original file off-chain (IPFS/S3)

### Detection
1. New upload arrives
2. SHA-256 check → exact match? → flag as copy
3. Perceptual hash check → similar (>90%)? → flag as derivative
4. Both checked against on-chain registry

### Payment Routing
Smart contract enforces:
- Original creator gets X% of revenue
- Copy-paster gets nothing or reduced share
- Automated, no human intervention

## Existing Partial Solutions

| Service | What | Gap |
|---------|------|-----|
| YouTube Content ID | Video/audio fingerprinting | YouTube-only, not open, no blockchain |
| Audible Magic | Audio fingerprinting | Enterprise only |
| Story Protocol | On-chain IP + royalties | Not video/audio dedup |
| Yakoa | NFT plagiarism detection | NFT-only |

**The gap:** No cross-platform content fingerprinting with automatic payment to original creator.

## Combined Vision: Content ID for the Internet + Payment

1. REGISTER → content gets exact hash + perceptual hash on-chain
2. DETECT → when copies appear anywhere, match to original
3. ROUTE PAYMENT → smart contract sends revenue to original creator
4. DISPUTE → full evidence trail for arbitration
