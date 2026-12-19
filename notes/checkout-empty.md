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
        - `command`: string is `checkout-empty <commit-id>`
    - output:
        - N/A
    - side effects:
        - TODO
    - questions
        - TODO
    - `git checkout-empty` = reconstruct a Git repo from a commit object (SHA1) hash ID
        - local Git repo root dir should be empty
            - delete all direct and nested files + directories in local Git project root directory to ensure this
    - figure out how to test this change locally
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
- PEDAC: Examples
    - TODO: add examples of previous command examples
- PEDAC: Data Structures And Algorithms
    - existing helper functions and code snippets (to use, update, or reference):
        - `does_object_exist(sha1_hash: string, object_type: string) -> boolean`
        - `write_tree_object(dir_path: string) -> hashmap`
        - `create_blob_object(file_path: string) -> hashmap`
        - `create_commit_object(tree_sha1: string, message: string, commit_sha1: string) -> string`
        - `ls-tree` command logic (for parsing entries in a tree object)
        - `cat-file` command logic (for reading / parsing a blob object)
    - new helper functions:
        - `create_file_from(params: hashmap) -> hashmap`
            - TODO
        - `tree_contents(tree_sha: string) -> array`
            - TODO
        - `create_dir_contents_from(params: hashmap) -> hashmap`
            - notes
                - may call `create_file_from()`
                - may call itself recursively
                - tree blobs only exist for non-empty folders / directories
            - set `tree_dict` to `tree_contents(params["tree_sha"])
            - return if `params["tree_sha"]` doesn't reference a Git object file in `./.git` dir
            - set array of hashmaps `tree_entries` to `tree_contents(params["tree_sha"])`
            - for each hashmap `entry` in `tree_entries`,
                - if `entry` is a blob object,
                    - create a file `entry["name"]` at the path `target_dir`
                - else (`entry` should be a tree object),
                    - set string path `dir_path` to `<params["target_dir"]>/entry["name"]`
                    - create all the directories (as needed) in `dir_path`
                    - set hashmap `new_params` empty
                    - set `new_params["tree_sha"]` to `entry["sha"]`
                    - set `new_params["target_dir"]` to `dir_path`
                    - `create_dir_contents_from(new_params)`
        - `parse_object(object_hash: string) -> hashmap`
            - TODO
        - `checkout_empty(commit_hash: string) -> boolean`
            - if not `does_object_exist(commit_hash)`,
                - return false
            - delete all direct and nested files and directories at the root directory of the Git project / repo excluding the `.git` folder
            - set hashmap `commit_dict` to `parse_object(commit_hash)`
            - set string `root_tree_hash` to UTF-8 decoded string from body value in `commit_dict`
            - set hashmap `root_tree_dict` to `parse_object(root_tree_hash)`
            - set bytes array `tree_entries` from body value in `root_tree_dict`
            - for each bytes object `entry` in `tree_entries`,
                - set string `object_hash` extracted from `entry`
                - set hashmap `entry_dict` to `parse_object(object_hash)`
                - if `entry` is a tree object,
                    - `create_dir_from(object_hash)`
                - else if `entry` is a blob object,
                    - `create_file_from(object_hash)`
            - return true
    - TODO
