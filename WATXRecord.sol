// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

/// @title WATX monthly record (data only)
/// @notice One entry per month: the global Water Scarcity Index, its data year, and the hashes that bind the
///   published files. No token, no payments, no balances: the contract cannot receive or hold value.
///   Entries can be added by the recorder only and can never be changed or deleted.
contract WATXRecord {
    struct Entry {
        uint16 wsiBps;        // global WSI x 10,000 (0.3343 -> 3343)
        uint16 dataYear;      // e.g. 2022
        bytes32 sourceHash;   // keccak256 of the JSON payload, the same hash as the testnet record
        bytes32 rowsSha256;   // SHA-256 of the canonical 181-row country file (zero if not bound)
        uint64 recordedAt;
    }

    address public immutable recorder;
    string public constant METHOD = "WSI v2.0, https://www.watx.io/method";
    mapping(uint32 => Entry) public entries;   // epoch YYYYMM -> entry
    uint32[] public epochs;

    event Recorded(uint32 indexed epoch, uint16 wsiBps, uint16 dataYear, bytes32 sourceHash, bytes32 rowsSha256);

    error NotRecorder();
    error AlreadyRecorded(uint32 epoch);
    error BadInput();

    constructor() {
        recorder = msg.sender;
    }

    function record(uint32 epoch, uint16 wsiBps, uint16 dataYear, bytes32 sourceHash, bytes32 rowsSha256) external {
        if (msg.sender != recorder) revert NotRecorder();
        if (entries[epoch].recordedAt != 0) revert AlreadyRecorded(epoch);
        uint32 month = epoch % 100;
        if (epoch < 202601 || month == 0 || month > 12 || wsiBps > 10_000 || dataYear < 2000 || sourceHash == bytes32(0))
            revert BadInput();
        entries[epoch] = Entry(wsiBps, dataYear, sourceHash, rowsSha256, uint64(block.timestamp));
        epochs.push(epoch);
        emit Recorded(epoch, wsiBps, dataYear, sourceHash, rowsSha256);
    }

    function count() external view returns (uint256) {
        return epochs.length;
    }
}
