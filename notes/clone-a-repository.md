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
        - `command`: string in format `clone <Github_repo_URL> <some_local_dir>`
    - output:
        - N/A
    - side effects:
        - TODO
    - questions
        - som
    - notes
        - check my `codecrafters-docker-python` repo
            - for how I made HTTP requests to an HTTP API endpoint
        - check my `codecrafters-git-python` repo
            - to copy and modify (if needed) my variable-length (varint) integer bytes parser function
                - modify to use bitwise operators for parsing individual bits in each byte
    - completed sub-stages / commands:
        - [x] `git checkout-empty <commit_sha>`
        - [ ] `git unpack-objects` (undeltified)
        - [ ] `git unpack-objects` (`REF_DELTA`)
        - [ ] `git ls-remote <url> HEAD`
        - [ ] `git clone <url> <dir>`
- PEDAC: Examples
    - TODO
- PEDAC: Data Structures And Algorithms
    - git clone URL
    - send HTTP GET request to GitHub server to get commit sha IDs
    - parse HTTP Response payload's `pkt-line` format bytes
    - find target SHA hash
    - send HTTP POST request to get bytes for SHA
    - pkt-lines / sidebands
    - get PACK bytes
    - parse PACKFILE bytes
    - reconstruct git objects
    - update local refs
    - checkout branch
    - update working directory of local repo