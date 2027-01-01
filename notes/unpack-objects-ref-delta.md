# Your Task

In this stage, you'll implement cloning a public repository from GitHub.

This is the last stage of the challenge, and probably the hardest across all of CodeCrafters!

We might split this into an extension with multiple stages in the future, but for now it's just one big stage.

We don't have detailed instructions for this stage, so you're all on your own here. A few pointers to get you started:

- [This forum post](https://forum.codecrafters.io/t/step-for-git-clone-implementing-the-git-protocol/4407) has some suggestions on how to incrementally implement this.
- You'll need to use Git's [Smart HTTP transfer protocol](https://www.git-scm.com/docs/http-protocol) for this.
- To know more about the protocol format, we recommend reading:
    - [gitprotocol-pack](https://git-scm.com/docs/gitprotocol-pack)
    - [gitformat-pack](https://git-scm.com/docs/gitformat-pack)
    - [Unpacking Git packfiles](https://codewords.recurse.com/issues/three/unpacking-git-packfiles)
    - [Sneaky git number encoding](https://medium.com/@concertdaw/sneaky-git-number-encoding-ddcc5db5329f)

# Tests

The tester will run your program like this:
```
$ /path/to/your_program.sh clone https://github.com/blah/blah <some_dir>
```

Your program must create `<some_dir>` and clone the given repository into it.

To verify your changes, the tester will:

- Check the contents of a random file
- Read commit object attributes from the `.git` directory


## How to pass this stage

### 1. Write code to pass this stage

Head over to your editor / IDE and implement your solution.

If you want a quick look at what functions to use or how to structure your code, we recommend looking at [Code Examples](https://app.codecrafters.io/courses/git/stages/mg6/code-examples).

### 2. Submit code

To run tests, make changes to your code and run the submit command:
```
codecrafters submit # Visit https://codecrafters.io/cli to install
```

To run tests, make changes to your code and run the following commands:
```
git add .
git commit --allow-empty -m "[any message]"
git push origin master
```

# Notes:

- PEDAC: Problem
    - input:
        - `command`: string is `unpack-objects <path_to_packfile>`
    - output:
        - N/A
    - side effects:
        - TODO
    - questions
        - how to run `git pack-objects --depth=0` correctly in a Git project root directory to create a Packfile(s) at `./git/objects/pack/` ?
        - Git Packfile format (with no object deltas)?
        - how to test `unpack-objects` (undeltified) function locally?
        - follow part of `Git Internals` section's tutorial / walkthrough in book `Pro Git`?
        - bitwise & bit shift operators needed to parse + rebuild an unsigned integer from big-endian encoded bytes?
            - how to mask over / ignore / cut off irrelevant bits in a byte?
            - how to "append" or "add" the payload bits from 2 bytes to form a larger (unsigned) integer?
        - bit manipulation basics?
        - optional to read / parse accompanying Packfile `.idx` index file when finding the end positions of objects in the binary Packfile `.pack`?
        - when decompressing an object entry's compressed contents in a Packfile via `zlib`, how to know when to stop (i.e., at last index / position of compressed content of object)?
            - options:
                - use Packfile's accompanying `.idx`-suffixed index file
                - ??
        - how to extract / check certain bits in a Python bytes object?
            - e.g., bits 2-4 inclusive in the first byte of a Git object entry (header) in a Packfile
            - use bitmask to filter them out?
    - Git "loose objects" = how Git objects are normally stored (i.e., not in a Packfile)
    - `git unpack-objects` (undeltified) function / feature
        - read a `.pack` Git Packfile stored at dir `.git/objects/pack/`
        - recreate / inflate the packed Git objects under dir `.git/objects/`
        - Git Packfile (binary) format?
    - network byte order = big endian encoded byte
    - Git Packfile format
        - Packfile header field uses big-endian integers
        - Packfile object entries use little-endian variable-length integers
        - 2+ unlike binary integer encodings
        - used for pushing + pulling remote Git repos over the network
        - 3 sets of files per "Packfile":
            - `pack-*.idx` = index file for looking up objects in `.pack` file
            - `pack-*.pack` = pack file that contains compressed objects
            - `pack-*.rev` = ?
        - variable-length unsigned integer (bytes) encoding in Pack file object headers:
            - first byte:
                - = MSB (1 bit) + object type (3 bits) + size (4 bits)
                    - if MSB is 1 -> include next byte in int
                    - if MSB is 0 -> this byte is end of int
            - subsequent bytes (byte 2 or later):
                - = MSB (1 bit) + size (7 bits)
                    - if MSB is 1 -> include next byte in int
                    - if MSB is 0 -> this byte is end of int
            - if unsigned int is represented of 2+ bytes,
                - int = build it little-endian (i.e., MSB is leftmost bit) ?
        ```
        PACK header
            signature (PACK)    (4 Bytes)
            version             (4 Bytes)
            object count        (4 Bytes)
        object entry 1 (excludes deltified objects)
            object header       (variable-length Bytes)
                object type     (variable-length Bytes)
                length of inflated / uncompressed data
            compressed content  ?
        ...
        object entry N (excludes deltified objects)
            object header       (variable-length Bytes)
                object type     (variable-length Bytes)
                length of inflated / uncompressed data
            compressed content  ?
        Checksum trailer
            SHA-1 checksum      (20 Bytes)
        ```
    - Git Pack (file) IDX files
        - skipped parsing
    - Git object types (by traits):
        ```
        Numeric Type | Git object | Packfile-specific
        -------------+------------+------------------
                   1 | Commit     | No
                   2 | Tree       | No
                   3 | Blob       | No
                   4 | Tag        | No
                   6 | OFS_DELTA  | Yes
                   7 | REF_DELTA  | Yes
        ```
        - skip handling `OFS_DELTA` objects in my implementation
    - Git object types + content patterns (header + body)
        - blobs (after Zlib decompression):
            ```
            blob <size>\0<content>
            ```
            - doesn't store its (the blog's) original file name
        - tree (after Zlib decompression):
            ```
            tree <size>\0
            <mode> <name>\0<20_byte_sha>
            <mode> <name>\0<20_byte_sha>
            ```
            - doesn't store its (the tree's) original dir / folder name
            - stores its direct children's (folder or file) names
        - commit (before Zlib compression):
            ```
            commit <size>\0tree <tree_sha>
            parent <parent_sha>
            author <name> <<email>> <timestamp> <timezone>
            committer <name> <<email>> <timestamp> <timezone>

            <commit message>
            ```
        - REF_DELTA:
            - composition =
                - object header +
                - object body
                    - base object SHA-1 hash (20 bytes) +
                    - delta instructions (zlib compressed)
                        - size of uncompressed / inflated base Git object +
                            - size is varint built from little-endian encoded bytes
                            - each constituent byte's payload bits are the last 7 bits (from left to right)
                        - size of uncompressed / inflated of Git object to create +
                            - size is varint built from little-endian encoded bytes
                            - each constituent byte's payload bits are the last 7 bits (from left to right)
                        - sequence of instructions
                            - 2 instruction types:
                                - COPY: copies data from base / referenced object to offset with size
                                - ADD: inserts bytes into target object
                            - each instruction is of variable-length bytes
            - stores the delta (i.e., differences / changes) from a base Git object
                - base object itself may be a `REF_DELTA` object
                - like a node pointing to its previous node in a linked list
            - how is its SHA-1 hash (hexadecimal string representation) computed?
                - = hash of its fully reconstructed non-`REF_DELTA`, non-`OFS_DELTA`, Git object's uncompressed body (binary) contents
            - are REF_DELTA objects written as local files in dir `.git/objects`?
                - no, they only exist as Git object entries in a Packfile
            ```
            TODO
            ```
    - REF_DELTA delta instructions byte encoding
        - COPY instructions (bytes)
            - TODO
        - ADD (i.e., insert) instructions (bytes)
            - TODO
    - misc
        - object identity != Packfile representation
        - REF_DELTA references object IDs (i.e., SHA-1 hashes in hexadecimal), not Packfile offsets
        - separate raw object contents from canonical Git object serializations
- PEDAC: Examples
    - TODO: add examples of previous command examples
- PEDAC: Data Structures And Algorithms
    - data structures:
        - list of non-`REF_DELTA` Git object JSON-like representation (by `parse_packfile_undeltified()`):
            ```
            objects: [
                object_N: {
                    offset: integer,
                    header: {
                        type: string,
                        size: integer,
                        next_offset: integer,
                        varint_bytes_count: integer,
                    },
                    body: {
                        hash: string,
                        bytes: bytes,
                        next_offset: integer,
                        compressed_size: integer
                    }
                }
            ]
            ```
        - `REF_DELTA` Git object JSON-like representation (by `parse_packfile_object_header()` and `parse_packfile_ref_delta_body`):
            ```
            object_N: {
                offset: integer, // TODO: verify if field is included
                header: {
                    type: string,
                    size: integer,
                    next_offset: integer,
                    varint_bytes_count: integer,
                },
                body: {
                    base_object_hash: string,   // refers to blob, tree, or commit object
                    base_object_size: integer,
                    target_object_size: integer,
                    instructions: [
                        COPY_N: {
                            type: string,
                            payload_size: integer,
                            base_offset: integer,
                            bytes_count: integer,
                            next_offset: integer
                        },
                        ADD_N: {
                            type: string,
                            payload_size: integer,
                            payload: bytes,
                            bytes_count: integer,
                            next_offset: integer
                        },
                        ...
                    ]
                    next_offset: integer,
                    compressed_size: integer
                }
            }
            ```
    - existing helper functions and code snippets (to use, update, or reference):
        - `git_object_type(packfile_object_byte_1: bytes) -> string`
        - `parse_packfile_object_header(data: bytes, offset: integer) -> hashmap`
        - `parse_packfile_object_body(data: bytes, offset: integer, has_delta: boolean = false) -> hashmap`
            - in `REF_DELTA` objects, offsets in `COPY` delta instructions apply to raw bytes after the object header in the object contents (i.e., offset 0 starts directly after the `blob <size>\0` byte header in a blob object)
                - my current implementation assumes the offset includes the object header bytes
            - TODO: fix
        - `parse_packfile_undeltified(packfile: file) -> hashmap`
            - move logic for recreating files of git objects (in `.git/objects/`) from Packfile into separate function
        - `create_git_object(object_type: string, sha1_hash: string, body: bytes) -> boolean`
    - new helper functions:
        - `inflate_ref_delta_object(hash_to_objects: hashmap, object_hash: string, object_packfile_offset: integer) -> hashmap`
            - overview:
                - method that recreates the canonical form (i.e., full representation) of a Git `REF_DELTA` object (i.e., hash + body contents)
                - recursive (or iterative?)
                - needed when the final reconstructed Git object doesn't exist in dir `.git/objects` and it should be created + written locally as a file
                - base case: current Git object is not of type REF_DELTA
                    - return its parsed hashmap representation
                - recursive case: current Git object is of type REF_DELTA
                    - get current object's base object's parsed hashmap representation
                    - apply changes to it base object hashmap from current object's hashmap representation
                    - return modified current object's hashmap representation
                - takes array or hashmap of parsed non-delta Git object hashmaps as a parameter
                    - parent hashmap uses SHA-1 hash string as key that points to hashmap
                        - for `REF_DELTA` objects where their SHA-1 hash can't be computed yet, use string `base_` prefix + their base object hash as the objects' keys
                - only needed when it's called to get the parameters to pass when calling `create_git_object()` to create / write non-delta Git objects (that don't already exist) as local binary files under dir `.git/objects`
            - TODO: to fix
                - determine base object's real Git object type? (to verify)
                - don't need recursion (fixed)
                - maybe use dequeue / queue for processing unresolved REF_DELTA objects until none remain? (to verify)
        - `create_git_objects(objects: array) -> boolean`
            - TODO
        - `parse_packfile(target_path: string) -> hashmap`
            - parses 20-byte SHA1 hash of base Git object
            - TODO: to fix
                - store unresolved / deflated REF_DELTA objects in a collection separate from resolved non-`REF_DELTA` objects
        - `parse_packfile_ref_delta_body(data: bytes, offset: integer)`
            - TODO: to fix
                - line 778 (fixed)
                - line 801 (fixed)
                - 20-byte SHA-1 that refers to base object hash are raw binary bytes, not UTF-8 text
                    - convert to hexadecimal string (verify fix)
                - verify return values of 2 `parse_ref_delta_size()` function calls
        - `parse_ref_delta_copy(data: bytes, offset: integer) -> hashmap`
            - pseudocode
                - store set / marked / kept bits as 1-indexed integers in array
                - track / count current bits shifted when building the multi-byte little-endian integer
                    - because need to maintain original bit positions / order of set offset + size bytes
            - TODO: to fix
                - omitted bytes don't simply take up 0's in bytes?
                - edge cases:
                    - `0x80` 1-byte COPY instruction (to verify)
                    - when offset is 0 (to verify)
                    - when payload (size) is 0 (to verify)
                    - optional bytes (to verify)
                    - byte consumption (to verify)
        - `parse_ref_delta_add(data: bytes, offset: integer) -> hashmap`
            - TODO: to fix
                - edge cases:
                    - length / size must be != 0 (to verify)
                    - instruction byte `0b0000_0000` is reserved (to verify)
                    - specified bytes must actually exist in byte stream (to verify)
                - literal data instructions (to verify)
        - `parse_ref_delta_size(data: bytes, offset: integer) -> hashmap`
            - TODO: to verify
                - base + target object size in REF_DELTA object in Packfile (to verify)
        - TODO
    - if `command` is `unpack-objects <path_to_packfile>`,
        - TODO
