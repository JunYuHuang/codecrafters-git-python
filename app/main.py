import sys
import os
import zlib
import hashlib
import stat
import time
from datetime import datetime
import io
import copy
from collections import deque

PACKFILE_HEADER_SIZE = 12
PACKFILE_HEADER_FIELD_SIZE = 4

def entry_from_path(entry_path: str) -> str:
    return entry_path.split(os.sep)[-1]

def entry_mode(dir_or_file: str) -> int:
    mode = os.stat(dir_or_file).st_mode
    if stat.S_ISDIR(mode):
        return 40000
    if stat.S_ISLNK(mode):
        return 120000
    return 100755 if os.access(dir_or_file, os.X_OK) else 100644

# TODO: update paths to not depend on (the program's) current working directory?
def create_blob_object(file_path: str) -> dict:
    # Create Git blob object and compress it
    file_fd = open(file_path, "rb")
    file_contents = file_fd.read()
    file_size = len(file_contents)
    blob_contents_bytes = f"blob {file_size}\0".encode() + file_contents
    blob_contents_compressed_bytes = zlib.compress(blob_contents_bytes)
    file_fd.close()

    # Write compressed Git blob object to file
    file_hash = hashlib.sha1(blob_contents_bytes).hexdigest()
    blob_dir = file_hash[:2]
    blob_name = file_hash[2:]
    blob_dir_path = f".{os.sep}.git{os.sep}objects{os.sep}{blob_dir}"
    blob_file_path = f"{blob_dir_path}{os.sep}{blob_name}"
    if not os.path.exists(blob_dir_path):
        os.mkdir(blob_dir_path)
    if not os.path.exists(blob_file_path):
        blob_fd = open(f"{blob_dir_path}{os.sep}{blob_name}", "wb")
        blob_fd.write(blob_contents_compressed_bytes)
        blob_fd.close()

    return {
        "mode": entry_mode(file_path),
        "name": entry_from_path(file_path),
        "hashlib_sha1_obj": hashlib.sha1(blob_contents_bytes)
    }

def dir_contents(dir_path: str) -> list:
    if not os.path.isdir(dir_path):
        return []

    def is_valid_entry(entry: str) -> bool:
        if entry == ".git":
            return False
        entry = f"{dir_path}{os.sep}{entry}"
        if os.path.isfile(entry):
            return True
        return os.path.isdir(entry) and len(os.listdir(entry)) > 0
        
    return sorted(filter(is_valid_entry, os.listdir(dir_path)))

# TODO: update paths to not depend on (the program's) current working directory?
def write_tree_object(dir_path: str) -> dict:
    contents = dir_contents(dir_path)
    if len(contents) == 0:
        return {}

    root_dir_size = 0
    entries = []
    for dir_or_file in contents:
        res_object = None
        entry = None
        dir_or_file_path = f"{dir_path}{os.sep}{dir_or_file}"
        if os.path.isfile(dir_or_file_path):
            res_object = create_blob_object(dir_or_file_path)
        else: # is dir
            res_object = write_tree_object(dir_or_file_path)
        if len(res_object.keys()) == 0:
            continue
        entry = f"{res_object["mode"]} {res_object["name"]}\0".encode()
        entry += res_object["hashlib_sha1_obj"].digest()
        root_dir_size += len(entry)
        entries.append(entry)

    tree_contents_bytes = f"tree {root_dir_size}\0".encode()
    for entry in entries:
        tree_contents_bytes += entry
    tree_hash = hashlib.sha1(tree_contents_bytes).hexdigest()
    tree_contents_compressed_bytes = zlib.compress(tree_contents_bytes)
    tree_dir = tree_hash[:2]
    tree_name = tree_hash[2:]
    tree_path = f".git{os.sep}objects{os.sep}{tree_dir}"
    if not os.path.exists(tree_path):
        os.mkdir(tree_path)
    with open(f"{tree_path}{os.sep}{tree_name}", "wb") as tree_fd:
        tree_fd.write(tree_contents_compressed_bytes)
    
    return {
        "mode": entry_mode(dir_path),
        "name": entry_from_path(dir_path),
        "hashlib_sha1_obj": hashlib.sha1(tree_contents_bytes)
    }

def does_object_exist(sha1_hash: str, object_type: str = "") -> bool:
    # `sha1_hash` should be a 40-char SHA-1 hexadecimal hash string
    if len(sha1_hash) != 40:
        return False
    object_path = (
        f".git{os.sep}objects{os.sep}{sha1_hash[:2]}{os.sep}{sha1_hash[2:]}"
    )
    if not os.path.exists(object_path):
        return False
    if object_type == "":
        return True
    object_fd = open(object_path, "rb")
    object_contents_uncompressed_bytes = zlib.decompress(object_fd.read())
    object_fd.close()
    return object_type.encode() == (
        object_contents_uncompressed_bytes[:len(object_type)]
    )

def create_commit_object(tree_sha: str, message: str, commit_sha: str = "") -> str:
    # Create Git commit object contents
    timestamp = round(time.time())
    timezone_offset = datetime.now().astimezone().strftime("%z")
    name = "John Doe"
    email = "john@example.com"
    commit_contents_str = (
        f"author {name} <{email}> {timestamp} {timezone_offset}\n" +
        f"committer {name} <{email}> {timestamp} {timezone_offset}\n" +
        f"\n{message}\n"
    )
    if commit_sha:
        commit_contents_str = f"parent {commit_sha}\n" + commit_contents_str
    commit_contents_str = f"tree {tree_sha}\n" + commit_contents_str
    commit_contents_uncompressed_bytes = commit_contents_str.encode()
    commit_size = len(commit_contents_uncompressed_bytes)
    commit_contents_uncompressed_bytes = (
        f"commit {commit_size}\0".encode() + commit_contents_uncompressed_bytes
    )

    # Compress Git Commit object contents + write to file
    new_commit_sha = hashlib.sha1(commit_contents_uncompressed_bytes).hexdigest()
    commit_dir_path = f".git{os.sep}objects{os.sep}{new_commit_sha[:2]}"
    if not os.path.exists(commit_dir_path):
        os.mkdir(commit_dir_path)
    commit_file_path = f"{commit_dir_path}{os.sep}{new_commit_sha[2:]}"
    with open(commit_file_path, "wb") as commit_fd:
        commit_fd.write(zlib.compress(commit_contents_uncompressed_bytes))

    return new_commit_sha

def parse_object(object_sha: str) -> dict:
    if not does_object_exist(object_sha):
        print(
            "[Error]: Failed to parse object from non-existent object hash" +
            f"'{blob_sha}'"
        )
        return {}
    object_path: str = (
        f".{os.sep}.git{os.sep}objects{os.sep}" +
        f"{object_sha[:2]}{os.sep}{object_sha[2:]}"
    )
    object_compressed_fd = open(object_path, "rb")
    object_uncompressed_bytes = zlib.decompress(object_compressed_fd.read())
    object_compressed_fd.close()
    first_space_pos = object_uncompressed_bytes.find(b' ')
    first_null_pos = object_uncompressed_bytes.find(b'\0')

    return {
        "type": object_uncompressed_bytes[:first_space_pos].decode(),
        "size": object_uncompressed_bytes[first_space_pos + 1:first_null_pos].decode(),
        "body": object_uncompressed_bytes[first_null_pos + 1:]
    }

def create_file_from(params: dict) -> dict:
    if (
        ("blob_sha" not in params) or
        type(params["blob_sha"]) != str or
        ("name" not in params) or
        type(params["name"]) != str or
        ("target_dir" not in params) or
        type(params["target_dir"]) != str or
        ("mode_permissions" not in params) or
        type(params["mode_permissions"]) != int
    ):
        print(
            "[Error]: Failed to create file missing 1+ params from list:" +
            " 'blob_sha', 'name', 'target_dir', 'mode_permissions'"
        )
        return {}

    if not does_object_exist(params["blob_sha"], "blob"):
        print(
            "[Error]: Failed to create file from non-existent blob hash " +
            f"'{params["blob_sha"]}'"
        )
        return {}
    if not os.path.exists(params["target_dir"]):
        os.makedirs(params["target_dir"])
    blob_dict: dict = parse_object(params["blob_sha"])
    file_path: str = f"{params["target_dir"]}{os.sep}{params["name"]}"
    file_fd = open(file_path, "wb")
    file_fd.write(blob_dict["body"])
    file_fd.close()

    # TODO: verify if Unix mode permissions are applied to created file
    if params["mode_permissions"] == 100644:
        os.chmod(file_path, 0o644)
    elif params["mode_permissions"] == 100755:
        os.chmod(file_path, 0o755)

    return {
        "size": blob_dict["size"],
        "path": file_path
    }

def tree_contents(tree_sha: str) -> list:
    if not does_object_exist(tree_sha, "tree"):
        print(
            "[Error]: Failed to traverse tree object from non-existent tree hash " +
            f"'{tree_sha}'"
        )
        return []
    
    res: list[dict] = []
    tree_body_bytes = parse_object(tree_sha)["body"]
    pos = 0
    tree_body_bytes_len = len(tree_body_bytes)

    while pos < tree_body_bytes_len:
        entry = {}

        # Get Git object Unix mode + object type
        space_pos = tree_body_bytes.find(b' ', pos)
        entry["mode"] = int(tree_body_bytes[pos:space_pos])
        entry["type"] = "tree" if entry["mode"] == 40000 else "blob"

        # Get Git object name
        name_start_pos = space_pos + 1
        null_pos = tree_body_bytes.find(b'\0', name_start_pos)
        entry["name"] = tree_body_bytes[name_start_pos:null_pos].decode()

        # Get Git object SHA-1 hash (21 = 20 + 1 -> 20 bytes stores SHA-1 hash)
        entry["sha"] = tree_body_bytes[null_pos + 1:null_pos + 21].hex()

        res.append(entry)
        pos = null_pos + 21

    return res

def create_dir_contents_from(params: dict) -> None:
    if (
        ("tree_sha" not in params) or
        type(params["tree_sha"]) != str or
        ("target_dir" not in params) or
        type(params["target_dir"]) != str
    ):
        print(
            "[Error]: Failed to create folder contents missing 1+ params" +
            " from list: 'tree_sha', 'target_dir'"
        )
        return

    tree_entries: list[dict] = tree_contents(params["tree_sha"])
    if not tree_entries:
        return

    for entry in tree_entries:
        if entry["type"] == "blob":
            blob_params = {
                "blob_sha": entry["sha"],
                "name": entry["name"],
                "target_dir": params["target_dir"],
                "mode_permissions": entry["mode"]
            }
            create_file_from(blob_params)
        elif entry["type"] == "tree":
            if not os.path.exists(params["target_dir"]):
                os.mkdir(params["target_dir"])
            dir_path = f"{params["target_dir"]}{os.sep}{entry["name"]}"
            if not os.path.exists(dir_path):
                os.mkdir(dir_path)
            tree_params = {
                "tree_sha": entry["sha"],
                "target_dir": dir_path
            }
            create_dir_contents_from(tree_params)

def checkout_empty(commit_sha: str) -> bool:
    if not does_object_exist(commit_sha, "commit"):
        print(
            "[Error]: Failed to checkout from non-existent commit hash " +
            f"'{commit_sha}'"
        )
        return False
    
    commit_dict = parse_object(commit_sha)
    root_tree_hash_start_pos = commit_dict["body"].find(b' ') + 1
    root_tree_hash_end_pos = commit_dict["body"].find(b'\n') - 1
    root_tree_hash: str = commit_dict["body"][
        root_tree_hash_start_pos:root_tree_hash_end_pos + 1
    ].decode()
    dir_params = { "tree_sha": root_tree_hash, "target_dir": "." }
    create_dir_contents_from(dir_params)

    return True

def git_object_type(packfile_object_type_bits: int) -> str:
    bits_to_type = {
        0b001: "commit",
        0b010: "tree",
        0b011: "blob",
        0b100: "tag",
        0b110: "ofs_delta",
        0b111: "ref_delta"
    }

    if (
        type(packfile_object_type_bits) != int or
        packfile_object_type_bits not in bits_to_type
    ):
        print(
            "[Error] Invalid first object type bits " +
            f"'{packfile_object_type_bits}' in Packfile"
        )
        return "INVALID_OBJECT_TYPE"
    
    return bits_to_type[packfile_object_type_bits]

def parse_packfile_object_header(data: bytes, offset: int) -> dict:
    INF = float("inf")
    DATA_LEN = len(data)

    if offset >= DATA_LEN:
        print(f"[Error]: Offset {offset} in bytestream is out of bounds")
        return {
            "type": "INVALID_OBJECT_TYPE",
            "size": INF,
            "next_offset": INF,
            "size_bytes_count": INF
        }

    bytes_count = 0
    object_type: str = ""
    varint: int = 0
    shift_bits: int = 0
    should_continue = True

    while offset < DATA_LEN and should_continue:
        byte_int = int.from_bytes(data[offset:offset + 1], byteorder='big')

        # `msb` is either a 1 or 0 in binary
        msb_int: int = byte_int >> 7
        should_continue = bool(msb_int)

        # (Bit) Composition of first byte in object entry header:
        # `m t t t s s s s`
        # - `m` = Most Significant Bit (MSB)
        #   - 1 -> keep reading next byte for building variable-length unsigned
        #       integer from little-endian encoded bytes
        #   - 0 -> this is the last byte of the variable-length unsigned integer
        # - `t` = Bits that compose the Git object type
        # - `s` = Bits used to build the variable-length unsigned integer from 
        #   from little-endian encoded bytes. Integer represents the size of the 
        #   uncompressed Git object that is stored compressed in the Packfile right
        #   after the last byte of the object entry header.
        if bytes_count == 0:
            object_type_mask: int = 0b0000_0111
            object_type_int: int = (byte_int >> 4) & object_type_mask
            object_type = git_object_type(object_type_int)

            varint_mask: int = 0b0000_1111
            payload_bits: int = byte_int & varint_mask
            varint = varint | (payload_bits << shift_bits)
            shift_bits += 4

        # (Bit) Composition of 2nd & each later bytes in object entry header:
        # `m s s s s s s s`
        # - `m` = Most Significant Bit (MSB)
        #   - 1 -> keep reading next byte for building variable-length unsigned
        #       integer from little-endian encoded bytes
        #   - 0 -> this is the last byte of the variable-length unsigned integer
        # - `s` = Bits used to build the variable-length unsigned integer from 
        #   from little-endian encoded bytes. Integer represents the size of the 
        #   uncompressed Git object that is stored compressed in the Packfile right
        #   after the last byte of the object entry header.
        else:
            varint_mask: int = 0b0111_1111
            payload_bits: int = byte_int & varint_mask
            varint = varint | (payload_bits << shift_bits)
            shift_bits += 7

        bytes_count += 1
        offset += 1

    # `varint` size excludes header bytes in a Git object's canonical form.
    # E.g., `blob <size>\0` bytes are excluded from a blob object's `varint` size

    return {
        "type": object_type,
        "size": varint,
        "next_offset": offset,
        "varint_bytes_count": bytes_count
    }

def parse_packfile_object_body(params: dict) -> dict:
    INF = float("inf")
    error_res = {
        "hash": "0",
        "bytes": b'\0',
        "next_offset": INF,
        "compressed_size": INF
    }
    if (
        ("data" not in params) or
        type(params["data"]) != bytes or
        ("offset" not in params) or
        type(params["offset"]) != int or
        ("uncompressed_size" not in params) or
        type(params["uncompressed_size"]) != int or
        ("object_type" not in params) or
        type(params["object_type"]) != str
    ):
        print(
            "[Error] Missing 1+ parameters from list:" +
            "data, offset, uncompressed_size, object_type"
        )
        print(f"Passed params:\n{params}")
        return error_res

    DATA_LEN = len(params["data"])
    if params["offset"] >= DATA_LEN:
        print(f"[Error]: Offset {params["offset"]} in bytestream is out of bounds")
        return error_res

    data_last_pos = DATA_LEN - params["offset"] - 1
    object_compressed_padded_bytes = params["data"][params["offset"]:]
    decompress_obj: zlib.Decompress = zlib.decompressobj()
    uncompressed_bytes: bytes = decompress_obj.decompress(
        object_compressed_padded_bytes
    )

    # Excludes object entry header size (e.g., ~1-2 bytes, but it can vary)
    compressed_size: int = (data_last_pos + 1 - len(decompress_obj.unused_data))

    next_offset = params["offset"] + compressed_size

    rebuilt_object_bytes = f"{params["object_type"]} ".encode()
    rebuilt_object_bytes += f"{params["uncompressed_size"]}\0".encode()
    rebuilt_object_bytes += uncompressed_bytes
    object_hash: str = hashlib.sha1(rebuilt_object_bytes).hexdigest()

    return {
        "hash": object_hash,
        "bytes": rebuilt_object_bytes,
        "next_offset": next_offset,
        "compressed_size": compressed_size
    }

def create_git_object(object_type: str, sha1_hash: str, body: bytes) -> bool:
    if does_object_exist(sha1_hash, object_type):
        return False

    object_dir_path = (
        f".git{os.sep}objects{os.sep}{sha1_hash[:2]}"
    )
    if not os.path.exists(object_dir_path):
        os.makedirs(object_dir_path)

    object_file_path = f"{object_dir_path}{os.sep}{sha1_hash[2:]}"
    object_file: io.BufferedReader = open(object_file_path, "wb")
    object_file.write(zlib.compress(body))
    object_file.close()

    return True

def create_git_objects(objects: list[dict]) -> bool:
    if len(objects) < 1:
        return False

    for obj in objects:
        obj_hash = (
            obj["body"]["hash"] if "hash" in obj["body"] else "UNKNOWN_HASH"
        )
        obj_type = obj["header"]["type"]

        if (
            not does_object_exist(obj_hash, obj_type) and
            obj_type != "ref_delta" and
            obj_type != "ofs_delta"
        ):
            obj_bytes = obj["body"]["bytes"]
            did_create_obj = create_git_object(obj_type, obj_hash, obj_bytes)

    return True

# Note: assumes Packfile has no `REF_DELTA` and `OFS_DELTA` type Git objects
def parse_packfile_undeltified(packfile: io.BufferedReader) -> dict:
    res = {
        "header": { "signature": "", "version": 0, "objects_count": 0 },
        "objects": {},
        "checksum": ""
    }

    # Read Packfile header
    pos = 0
    packfile.seek(pos)
    res["header"]["signature"] = packfile.read(PACKFILE_HEADER_FIELD_SIZE).decode()

    pos += PACKFILE_HEADER_FIELD_SIZE
    packfile.seek(pos)
    res["header"]["version"] = int.from_bytes(
        packfile.read(PACKFILE_HEADER_FIELD_SIZE), byteorder="big"
    )

    pos += PACKFILE_HEADER_FIELD_SIZE
    packfile.seek(pos)
    res["header"]["objects_count"] = int.from_bytes(
        packfile.read(PACKFILE_HEADER_FIELD_SIZE), byteorder="big"
    )

    # Read Packfile object entries
    packfile.seek(0)
    packfile_bytes: bytes = packfile.read()
    offset = PACKFILE_HEADER_SIZE
    checksum_start = len(packfile_bytes) - 20

    while offset < checksum_start:
        object_header_dict = parse_packfile_object_header(
            packfile_bytes, offset
        )
        object_body_params = {
            "data": packfile_bytes,
            "offset": object_header_dict["next_offset"],
            "uncompressed_size": object_header_dict["size"],
            "object_type": object_header_dict["type"]
        }
        object_body_dict = parse_packfile_object_body(object_body_params)
        object_dict = {
            "offset": offset,
            "header": object_header_dict,
            "body": object_body_dict
        }
        res["objects"][object_body_dict["hash"]] = object_dict

        offset = object_body_dict["next_offset"]

    # Read Packfile SHA-1 checksum trailer
    res["checksum"] = packfile_bytes[checksum_start:].hex()

    return res

def parse_ref_delta_size(data: bytes, offset: int) -> dict:
    INF = float("inf")
    DATA_LEN = len(data)

    if type(offset) != int or offset < 0 or offset >= DATA_LEN:
        print(f"[Error]: Offset {offset} in bytestream is out of bounds")
        return {
            "size": INF,
            "bytes_count": INF,
            "next_offset": INF
        }
    
    bytes_count = 0
    varint: int = 0
    shift_bits: int = 0
    should_continue = True

    while offset < DATA_LEN and should_continue:
        byte_int = int.from_bytes(data[offset:offset + 1], byteorder='big')

        # `msb` is either a 1 or 0 in binary
        msb_int: int = byte_int >> 7
        should_continue = bool(msb_int)

        # Composition of bits in REF_DELTA size byte:
        # `m s s s s s s s`
        # - `m` = Most Significant Bit (MSB)
        #   - 1 -> keep reading next byte for building variable-length unsigned
        #       integer from little-endian encoded bytes
        #   - 0 -> this is the last byte of the variable-length unsigned integer
        # - `s` = Bits used to build the variable-length unsigned integer from 
        #   from little-endian encoded bytes.
        varint_mask: int = 0b0111_1111
        payload_bits: int = byte_int & varint_mask
        varint = varint | (payload_bits << shift_bits)
        shift_bits += 7

        bytes_count += 1
        offset += 1
    
    return {
        "size": varint,
        "bytes_count": bytes_count,
        "next_offset": offset
    }

def ref_delta_instruction_type(first_byte: bytes) -> str:
    if type(first_byte) != bytes or len(first_byte) != 1:
        print(
            "[Error] Invalid first byte of REF_DELTA instruction: " +
            f"'{first_byte}'"
        )
        return "INVALID_INSTRUCTION_TYPE"

    data_int = int.from_bytes(first_byte, byteorder="big")
    if data_int == 0b0000_0000:
        print(
            "[Error] Reserved REF_DELTA instruction: " +
            f"'{first_byte}'"
        )
        return "RESERVED_INSTRUCTION_TYPE"

    return "COPY" if data_int >= 0b1000_0000 else "ADD"

def parse_ref_delta_copy(data: bytes, offset: int) -> dict:
    INF = float("inf")
    DATA_LEN = len(data)
    res = {
        "type": "COPY",
        "payload_size": INF,
        "base_offset": INF,
        "bytes_count": INF,
        "next_offset": INF
    }

    if type(offset) != int or offset < 0 or offset >= DATA_LEN:
        print(f"[Error] Offset {offset} in bytestream is out of bounds")
        return res
    
    # First byte (bit) composition in a REF_DELTA instruction bytestream
    # `m s s s o o o o`
    # - `m` = Most Significant Bit (MSB)
    #   - 1 -> is REF_DELTA COPY instruction
    #   - 0 -> is REF_DELTA ADD instruction
    # - `s` = Bits that represent the following size bytes that compose the 
    # variable-length, unsigned integer using little-endian byte encoding
    #   - 1 -> set / keep the `nth`-positioned size byte when composing the
    #   varint size
    #   - 0 -> unset / ignore the `nth`-positioned size byte when composing the 
    #   varint size
    # - `o` = Bits that represent the following offset bytes that compose the 
    # variable-length, unsigned integer using little-endian byte encoding
    #   - 1 -> set / keep the `nth`-positioned offset byte when composing the
    #   varint offset
    #   - 0 -> unset / ignore the `nth`-positioned offset byte when composing
    #   the varint offset
    first_byte_int: int = data[offset]
    if first_byte_int == 0b0000_0000:
        print(
            f"[Error] Byte '{data[offset:offset + 1]}' is a non-implemented" +
            "reserved delta instruction"
        )
        return res

    msb_int: int = first_byte_int >> 7
    if msb_int == 0:
        print(
            f"[Error] Byte '{data[offset:offset + 1]}' is not the first byte" +
            " of a REF_DELTA COPY instruction"
        )
        return res

    # Size byte positions are 1-indexed `s<index>` in the first byte's bits:
    # 1 s3 s2 s1 o4 o3 o2 o1
    MAX_SIZE_BYTES = 3
    MAX_OFFSET_BYTES = 4
    kept_size_byte_positions: list[int] = []
    payload_size_bits_int = (first_byte_int >> MAX_OFFSET_BYTES) & 0b0000_0111
    for pos in range(MAX_SIZE_BYTES):
        should_keep_byte = (payload_size_bits_int & 0b0000_0001) == 1
        if should_keep_byte:
            kept_size_byte_positions.append(pos + 1)
        payload_size_bits_int = payload_size_bits_int >> 1

    # Offset byte positions are 1-indexed `o<index>` in the first byte's bits:
    # 1 s3 s2 s1 o4 o3 o2 o1
    kept_offset_byte_positions: list[int] = []
    base_offset_bits_int = first_byte_int & 0b0000_1111
    for pos in range(MAX_OFFSET_BYTES):
        should_keep_byte = (base_offset_bits_int & 0b0000_0001) == 1
        if should_keep_byte:
            kept_offset_byte_positions.append(pos + 1)
        base_offset_bits_int = base_offset_bits_int >> 1

    # Read offset varint from kept offset bytes with little-endian byte encoding
    offset += 1
    base_offset = 0
    shift_bits = 0

    for offset_byte_pos in kept_offset_byte_positions:
        byte_int: int = data[offset]

        # Add prefix 0 bits to maintain original bit positions in offset bytes
        bits_to_shift = (offset_byte_pos - 1) * 8
        while shift_bits < bits_to_shift:
            shift_bits += 8

        base_offset = base_offset | (byte_int << shift_bits)

        shift_bits += 8
        offset += 1

    res["base_offset"] = base_offset

    # Read size varint from kept size bytes with little-endian byte encoding
    payload_size = 0
    shift_bits = 0

    for size_byte_pos in kept_size_byte_positions:
        byte_int: int = data[offset]

        # Add prefix 0 bits to maintain original bit positions in size bytes
        bits_to_shift = (size_byte_pos - 1) * 8
        while shift_bits < bits_to_shift:
            shift_bits += 8

        payload_size = payload_size | (byte_int << shift_bits)

        shift_bits += 8
        offset += 1

    # Per the docs (https://git-scm.com/docs/gitformat-pack), size becomes
    # 0x10000 (65,536) if it is 0
    res["payload_size"] = payload_size if payload_size != 0 else 65_536

    res["bytes_count"] = (
        1 + len(kept_offset_byte_positions) + len(kept_size_byte_positions)
    )

    res["next_offset"] = offset

    return res

def parse_ref_delta_add(data: bytes, offset: int) -> dict:
    INF = float("inf")
    DATA_LEN = len(data)
    res = {
        "type": "ADD",
        "payload_size": INF,
        "payload": b'',
        "bytes_count": INF,
        "next_offset": INF
    }

    if type(offset) != int or offset < 0 or offset >= DATA_LEN:
        print(f"[Error] Offset {offset} in bytestream is out of bounds")
        return res
    
    # First byte (bit) composition in a REF_DELTA instruction bytestream
    # `m s s s s s s s`
    # - `m` = Most Significant Bit (MSB)
    #   - 1 -> is REF_DELTA COPY instruction
    #   - 0 -> is REF_DELTA ADD instruction
    # - `s` = Bits that represent the (payload) size integer
    first_byte_int = data[offset]
    if first_byte_int == 0b0000_0000:
        print(
            f"[Error] Byte '{data[offset:offset + 1]}' is a non-implemented" +
            "reserved delta instruction"
        )
        return res

    msb_int: int = first_byte_int >> 7
    if msb_int == 1:
        print(
            f"[Error] Byte '{data[offset:offset + 1]}' is not the first byte" +
            " of a REF_DELTA ADD instruction"
        )
        return res

    payload_size: int = first_byte_int & 0b0111_1111
    if payload_size == 0:
        print("[Error] REF_DELTA ADD instruction (payload) size cannot be 0")
        return res

    offset += 1
    payload_bytes: bytes = b''
    if payload_size > 0:
        payload_bytes = data[offset:offset + payload_size]

    res["payload"] = payload_bytes
    res["payload_size"] = payload_size
    res["bytes_count"] = 1 + payload_size
    res["next_offset"] = offset + payload_size

    return res

# Reference: https://git-scm.com/docs/gitformat-pack
def parse_packfile_ref_delta_body(params: dict) -> dict:
    INF = float("inf")
    res = {
        "base_object_hash": "",
        "base_object_size": INF,
        "target_object_size": INF,
        "instructions": [],
        "next_offset": INF,
        "compressed_size": INF
    }

    if (
        ("data" not in params) or
        type(params["data"]) != bytes or
        ("offset" not in params) or
        type(params["offset"]) != int
    ):
        print(
            "[Error] Missing 1+ parameters from list:" +
            "data, offset"
        )
        print(f"Passed params:\n{params}")
        return res

    data: bytes = params["data"]
    offset: int = params["offset"]
    DATA_LEN = len(data)

    if type(offset) != int or offset < 0 or offset >= DATA_LEN:
        print(f"[Error]: Offset {offset} in bytestream is out of bounds")
        return res

    res["base_object_hash"] = data[offset:offset + 20].hex()
    offset += 20

    # Decompress rest of REF_DELTA body with zlib
    decompress_obj: zlib.Decompress = zlib.decompressobj()
    uncompressed_bytes: bytes = decompress_obj.decompress(data[offset:])
    UNCOMPRESSED_BYTES_LEN = len(uncompressed_bytes)
    uncompressed_offset = 0
    data_last_pos = DATA_LEN - offset - 1

    # Excludes object entry header size (e.g., ~1-2 bytes, but it can vary)
    res["compressed_size"] = data_last_pos + 1 - len(decompress_obj.unused_data)
    res["next_offset"] = offset + res["compressed_size"]

    # Read base object size
    base_object_size_dict = parse_ref_delta_size(
        uncompressed_bytes, uncompressed_offset
    )
    res["base_object_size"] = base_object_size_dict["size"]
    uncompressed_offset = base_object_size_dict["next_offset"]

    # Read target (to create) object size
    target_object_size_dict = parse_ref_delta_size(
        uncompressed_bytes, uncompressed_offset
    )
    res["target_object_size"] = target_object_size_dict["size"]
    uncompressed_offset = target_object_size_dict["next_offset"]

    # Read ADD & COPY delta instructions
    while uncompressed_offset < UNCOMPRESSED_BYTES_LEN:
        first_byte: bytes = uncompressed_bytes[
            uncompressed_offset:uncompressed_offset + 1
        ]
        instruction_type = ref_delta_instruction_type(first_byte)
        instruction_dict = {}

        if instruction_type == "COPY":
            instruction_dict = parse_ref_delta_copy(
                uncompressed_bytes, uncompressed_offset
            )
        elif instruction_type == "ADD":
            instruction_dict = parse_ref_delta_add(
                uncompressed_bytes, uncompressed_offset
            )
        
        if instruction_dict:
            res["instructions"].append(instruction_dict)

        uncompressed_offset = instruction_dict["next_offset"]

    return res

# Rebuilds a non-REF_DELTA object from a REF_DELTA + a non-REF_DELTA
# Assumes `hash_to_objects` has non-delta object entries only
# Example cases:
# - commit object
# - tree object <- REF_DELTA object
# - blob object <- blob object (created from REF_DELTA) <- REF_DELTA object
def inflate_ref_delta_object(hash_to_objects: dict, object_dict: dict) -> dict:
    if type(hash_to_objects) != dict or type(object_dict) != dict:
        print(
            "[Error] Missing 1+ parameters from list:" +
            "hash_to_objects, object_dict"
        )
        print(f"Passed params:\n{params}")
        return {}

    object_type: str = object_dict["header"]["type"]
    if object_type != "ref_delta":
        print(f"[Error] Cannot inflate non-REF_DELTA object '{object_dict}'")
        return {}

    base_object_hash: str = object_dict["body"]["base_object_hash"]
    if base_object_hash not in hash_to_objects:
        print(
            f"[Error] Base object of '{object_dict}' with hash " +
            f"'{base_object_hash}' does not exist"
        )
        return {}

    base_object_dict = hash_to_objects[base_object_hash]
    target_object_dict = copy.deepcopy(base_object_dict)

    # Update relevant key-value entries in `target_object_dict`:
    target_object_dict["offset"] = object_dict["offset"]
    target_object_dict["header"]["size"] = object_dict["body"]["target_object_size"]

    # Skip updating these fields in `target_object_dict` because they don't matter when rebuilding
    # a non-REF_DELTA object:
    # - `target_object_dict["header"]["next_offset"]`
    # - `target_object_dict["header"]["varint_bytes_count"]`

    # Mark compressed size as -1 because we don't want to give a false number, but it doesn' matter
    target_object_dict["body"]["compressed_size"] = -1

    target_object_body_bytes = b''

    for instruction in object_dict["body"]["instructions"]:
        payload_bytes: bytes = b''

        if instruction["type"] == "ADD":
            payload_bytes = instruction["payload"]
        elif instruction["type"] == "COPY":
            base_object_bytes = base_object_dict["body"]["bytes"]
            base_object_header_end = base_object_bytes.find(b'\0')
            base_object_body_bytes = base_object_bytes[base_object_header_end + 1:]
            payload_size = instruction["payload_size"]
            base_offset = instruction["base_offset"]
            payload_bytes = base_object_body_bytes[
                base_offset:base_offset + payload_size
            ]

        target_object_body_bytes += payload_bytes

    target_object_type = target_object_dict["header"]["type"]
    target_object_header_bytes = (
        f"{target_object_type} {len(target_object_body_bytes)}\0".encode()
    )
    target_object_dict["body"]["bytes"] = (
        target_object_header_bytes + target_object_body_bytes
    )
    target_object_hash = hashlib.sha1(
        target_object_dict["body"]["bytes"]
    ).hexdigest()
    target_object_dict["body"]["hash"] = target_object_hash

    hash_to_objects[target_object_hash] = target_object_dict

    return target_object_dict

# Assumes no `OFS_DELTA` objects are in Packfile
def parse_packfile(packfile: io.BufferedReader) -> dict:
    res = {
        "header": { "signature": "", "version": 0, "objects_count": 0 },
        "objects": {},
        "checksum": ""
    }

    # Read Packfile header
    pos = 0
    packfile.seek(pos)
    res["header"]["signature"] = packfile.read(PACKFILE_HEADER_FIELD_SIZE).decode()

    pos += PACKFILE_HEADER_FIELD_SIZE
    packfile.seek(pos)
    res["header"]["version"] = int.from_bytes(
        packfile.read(PACKFILE_HEADER_FIELD_SIZE), byteorder="big"
    )

    pos += PACKFILE_HEADER_FIELD_SIZE
    packfile.seek(pos)
    res["header"]["objects_count"] = int.from_bytes(
        packfile.read(PACKFILE_HEADER_FIELD_SIZE), byteorder="big"
    )

    # Read Packfile object entries
    packfile.seek(0)
    packfile_bytes: bytes = packfile.read()
    offset = PACKFILE_HEADER_SIZE
    checksum_start = len(packfile_bytes) - 20
    ref_delta_objects: list[dict] = deque([])

    while offset < checksum_start:
        object_header_dict = parse_packfile_object_header(
            packfile_bytes, offset
        )
        object_body_params = {
            "data": packfile_bytes,
            "offset": object_header_dict["next_offset"],
            "uncompressed_size": object_header_dict["size"],
            "object_type": object_header_dict["type"]
        }
        object_dict = {}
        object_body_dict = {}

        if object_header_dict["type"] == "ref_delta":
            object_body_dict = parse_packfile_ref_delta_body(object_body_params)
        elif object_header_dict["type"] != "ofs_delta":
            object_body_dict = parse_packfile_object_body(object_body_params)

        object_dict = {
            "offset": offset,
            "header": object_header_dict,
            "body": object_body_dict
        }

        if object_header_dict["type"] == "ref_delta":
            ref_delta_objects.append(object_dict)
        else:
            res["objects"][object_body_dict["hash"]] = object_dict

        offset = object_body_dict["next_offset"]

    # Resolve / inflate / rebuild REF_DELTA's into non-REF_DELTA objects
    while len(ref_delta_objects) > 0:
        ref_delta_dict: dict = ref_delta_objects.popleft()
        base_object_hash: str = ref_delta_dict["body"]["base_object_hash"]

        if base_object_hash not in res["objects"]:
            ref_delta_objects.append(ref_delta_dict)
            continue

        base_object_dict: dict = res["objects"][base_object_hash]
        target_object_dict = inflate_ref_delta_object(
            res["objects"], ref_delta_dict
        )
        target_object_sha = target_object_dict["body"]["hash"]
        res["objects"][target_object_sha] = target_object_dict

    # Read Packfile SHA-1 checksum trailer
    res["checksum"] = packfile_bytes[checksum_start:].hex()

    return res

def main():
    command = sys.argv[1] if len(sys.argv) > 1 else ""
    if command == "init":
        dirs = [".git", ".git/objects", ".git/refs"]
        for git_dir in dirs:
            if not os.path.exists(git_dir):
                os.mkdir(git_dir)
        with open(".git/HEAD", "w") as f:
            f.write("ref: refs/heads/main\n")
        print("Initialized git directory")
    # TODO: update paths to not depend on (the program's) current working directory?
    elif command == "cat-file":
        if len(sys.argv) != 4 or sys.argv[2] != "-p" or len(sys.argv[3]) != 40:
            print("[Error] Usage: cat-file -p <blob_sha>")
            return
        blob_sha = sys.argv[3]
        blob_path = (
            f".{os.sep}.git{os.sep}objects{os.sep}" +
            f"{blob_sha[:2]}{os.sep}{blob_sha[2:]}"
        )
        if not os.path.exists(blob_path):
            print(f"[Error] Blob does not exist at '{blob_path}'")
            return
        blob_dict = parse_object(blob_sha)
        print(blob_dict["body"].decode(), end="")
    elif command == "hash-object":
        if len(sys.argv) != 4 or sys.argv[2] != "-w" or len(sys.argv[3]) < 1:
            print("[Error] Usage: hash-object -w <file>")
            return
        file = sys.argv[3]
        if not os.path.exists(file):
            print(f"[Error] File '{file}' does not exist")
            return

        file_dict = create_blob_object(file)
        print(file_dict["hashlib_sha1_obj"].hexdigest())
    elif command == "ls-tree":
        passed_args_count = len(sys.argv)
        if not (3 <= passed_args_count <= 4):
            print("[Error] Usage: ls-tree [--name-only] <tree_sha>")
            return
        tree_sha = sys.argv[-1]
        tree_entries: list[dict] = tree_contents(tree_sha)
        if not tree_contents:
            return
        is_name_only = (len(sys.argv) == 4 and sys.argv[2] == "--name-only")

        for entry in tree_entries:
            if is_name_only:
                print(entry["name"])
            else:
                print(
                    f"{entry["mode"]:06d}" +
                    f" {entry["type"]} {entry["sha"]}    {entry["name"]}"
                )
    elif command == "write-tree":
        tree_obj = write_tree_object(".")
        print(tree_obj["hashlib_sha1_obj"].hexdigest())
    elif command == "commit-tree":
        argv_len = len(sys.argv)
        proper_use = (
            "[Error] Usage: commit-tree <tree_sha> " +
            "[-p <commit_sha>] -m \"<message>\""
        )
        if argv_len != 5 and argv_len != 7:
            print(proper_use)
            print("[Error] Invalid number of arguments passed")
            return
        if (argv_len == 7 and sys.argv[3] != "-p") or sys.argv[-2] != "-m":
            print(proper_use)
            print("[Error] Invalid flags passed")
            return
        if len(sys.argv[-1]) < 1:
            print(proper_use)
            print(
                "[Error] Commit message must enclosed by double " +
                "quotes and not be empty"
            )
            print(f"Commit message: '{sys.argv[-1]}'")
            return
        if not does_object_exist(sys.argv[2], "tree"):
            print(f"[Error] Tree object '{sys.argv[2]}' does not exist")
            return
        if argv_len == 7 and not does_object_exist(sys.argv[4], "commit"):
            print(f"[Error] Commit object '{sys.argv[4]}' does not exist")
            return

        has_commit_sha = argv_len == 7
        commit_sha = sys.argv[4] if has_commit_sha else ""
        new_commit_sha = create_commit_object(
            sys.argv[2], sys.argv[-1], commit_sha
        )

        print(new_commit_sha)
    # Note: command is not explicitly needed to pass challenge
    elif command == "checkout-empty":
        passed_args_count = len(sys.argv)
        if passed_args_count != 3:
            print("[Error] Usage: checkout-empty <commit_sha>")
            return
        commit_sha = sys.argv[-1]
        commit_path = (
            f".{os.sep}.git{os.sep}objects{os.sep}" +
            f"{commit_sha[:2]}{os.sep}{commit_sha[2:]}"
        )
        if not os.path.exists(commit_path):
            print(f"[Error] Object with hash '{commit_sha}' does not exist")
            return
        checkout_empty(commit_sha)
    # Note: command is not explicitly needed to pass challenge
    elif command == "unpack-objects-undeltified":
        passed_args_count = len(sys.argv)
        if passed_args_count != 3:
            print("[Error] Usage: unpack-objects-undeltified <path_to_packfile>")
            return
        packfile_path = sys.argv[-1]
        if not os.path.exists(packfile_path):
            print(f"[Error] Packfile at path '{packfile_path}' does not exist")
            return

        packfile: io.BufferedReader = open(packfile_path, "rb")
        packfile_dict = parse_packfile_undeltified(packfile)
        create_git_objects(packfile_dict["objects"].values())

        print("==> Packfile:")
        print(f"Header:\n{packfile_dict["header"]}")
        for object_dict in packfile_dict["objects"].values():
            print(f"Object:\n{object_dict}")
        print(f"Checksum:\n{packfile_dict["checksum"]}")
    # Note: command is not explicitly needed to pass challenge
    elif command == "unpack-objects":
        passed_args_count = len(sys.argv)
        if passed_args_count != 3:
            print("[Error] Usage: unpack-objects <path_to_packfile>")
            return
        packfile_path = sys.argv[-1]
        if not os.path.exists(packfile_path):
            print(f"[Error] Packfile at path '{packfile_path}' does not exist")
            return
            
        packfile: io.BufferedReader = open(packfile_path, "rb")
        packfile_dict = parse_packfile(packfile)
        create_git_objects(packfile_dict["objects"].values())

        print("==> Packfile:")
        print(f"Header:\n{packfile_dict["header"]}")
        print("Non-Delta Objects:")
        for object_dict in packfile_dict["objects"].values():
            print(f"Object:\n{object_dict}")
        print(f"Checksum:\n{packfile_dict["checksum"]}")
    else:
        raise RuntimeError(f"Unknown command #{command}")

if __name__ == "__main__":
    main()
