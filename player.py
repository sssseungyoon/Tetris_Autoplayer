from board import Direction, Rotation, Action, Block 
from random import Random
import time


class Player:
    def choose_action(self, board):
        raise NotImplementedError


class RandomPlayer(Player):
    block_no = 0
    DEBUG = False

    def __init__(self, seed=None):
        self.random = Random(seed)

    def print_board(self, board):
        print("--------")
        for y in range(24):
            s = ""
            for x in range(10):
                if (x,y) in board.cells:
                    s += "#"
                else:
                    s += "."
            print(s, y)

    def score_board(self, board):
        """
        Evaluates the board using a weighted sum of features:
        - Max column height
        - Holes
        - Bumpiness
        - Complete lines
        """
        width = board.width
        height = board.height

        # Compute column heights and holes
        heights = [0] * width
        holes = [0] * width
        for x in range(width):
            cells_per_col = [(24 - y) for (cx, y) in board.cells if cx == x]
            if cells_per_col:
                heights[x] = max(cells_per_col)
                holes[x] = heights[x] - len(cells_per_col)
        
        max_height = max(heights)
        total_holes = sum(holes)

        # Compute bumpiness
        bumpiness = sum(abs(heights[i] - heights[i + 1]) for i in range(width - 1))

        # Count complete lines
        complete_lines = 0
        for y in range(height):
            if all((x, y) in board.cells for x in range(width)):
                complete_lines += 1
        

        wells = [(0,False)] * width #well[_][0] = length(int); well[_][1] = coverance (Bool)
        well_height = 0
        well_covered = False

        for x in range(width):
            # check if column x is a well candidate
            # orders from low to high
            col_empty_positions = [y for y in range(heights[x])
                                if (x,y) not in board.cells]

            if not col_empty_positions:
                continue

            # check continuity
            continuous = True
            for i in range(1, len(col_empty_positions)):
                if col_empty_positions[i] != col_empty_positions[i-1] - 1:
                    continuous = False
                    break

            if continuous:
                well_height = len(col_empty_positions)
                # only check “covered” if well is longer than 2
                if well_height > 2:
                    # check if the cell just above the top of the well is filled
                    top_y = col_empty_positions[0] + 1
                    if (x, top_y) in board.cells:
                        well_covered = True
                    else:
                        well_covered = False
                else:
                    well_covered = False

                wells[x] = (well_height, well_covered)
        
        well_height, well_covered = max(wells, key=lambda w: w[0])
        number_of_wells = sum(1 for well in wells if well[0] > 0)

       # Optimized weights for 400-piece limit
        weight_height = -4.0
        weight_bumpiness = -10.0
        weight_holes = -8000  # Holes are death - never create them
        
        # Emergency height penalty
        if max_height > 18:
            weight_height = -150.0
            weight_bumpiness = -100.0

        # Well strategy - maintain ONE clean well for tetrises
        if number_of_wells > 1:
            weight_well = -100.0  # Multiple wells are bad
        elif well_covered:
            weight_well = -30.0  # Covered well is bad
        elif well_height >= 8:
            weight_well = -20.0  # Too deep without tetris opportunity
        elif 4 <= well_height <= 7:
            weight_well = +15.0  # Perfect tetris setup
        elif well_height > 0:
            weight_well = -5.0   # Shallow well not useful
        else:
            weight_well = 0.0

        # Aggressive tetris-focused scoring
        line_weights = {
            0: 0,
            1: -3000,    # Heavily punish singles
            2: -2000,    # Heavily punish doubles  
            3: -500,     # Punish triples
            4: +5000,    # Massive reward for tetrises (1600 points * multiplier)
        }



        weight_complete_lines = line_weights.get(complete_lines, 0)

        score = (weight_height * (max_height**1.4) +
                weight_holes * total_holes +
                weight_bumpiness * bumpiness +
                weight_well * well_height +
                weight_complete_lines
                + 100)

        # Optional debug prints
        if self.DEBUG:
            print("scoreboard for each iteration: ")
            self.print_board(board)
            print("block_no", self.block_no)
            print("Heights:", heights)
            print("Holes:", holes, "Total:", total_holes)
            print("Bumpiness:", bumpiness)
            print("Complete lines:", complete_lines)
            print("Score:", score)

        return score

    # you have to be careful with move_towards and get_target_x, as they directly manipulate the 
    # board. Make sure to check if board.falling is None everytime you are accessing the board.falling attribute
    def move_towards(self, board, target_x, target_rotation):
        if board.falling is None:
            return

        for _ in range(target_rotation):
            if board.falling is None:
                break
            try:
                board.rotate(Rotation.Clockwise)
            except:
                break

        if board.falling is None:
            return
        x_diff = target_x - board.falling.left

        while board.falling and x_diff != 0:
            try:
                if x_diff > 0:
                    board.move(Direction.Right)
                    x_diff -= 1
                else:
                    board.move(Direction.Left)
                    x_diff += 1
            except:
                break
        

        # something was wrong with while board.falling condition when dropping the block
        if (board.falling is not None):
            board.move(Direction.Drop)
        else: 
            return
        
        if self.DEBUG:
            print("Sandbox Board after move_towards: ")
            self.print_board(board)
            print("block_no", self.block_no)

    def get_target_x(self, board):
        array = [0, 0, 0, 0]
        test_board = board.clone()
        for r in range(4):
            if test_board.falling is None:
                break
            array[r] = test_board.width - (test_board.falling.right - test_board.falling.left)
            test_board.rotate(Rotation.Clockwise)
        return array

    def choose_action(self, board):
        # calculates the max x-coordinate of the block's left based on
        # the width of the block for rotation variations
        x_iter = self.get_target_x(board)

        best_action = (None, None)
        best_score = float("-inf")
        self.block_no += 1


        for t_r in range(4):
            for t_x in range(x_iter[t_r]):
                sandbox = board.clone()
                # rotate and move the blocks on the sandbox board
                self.move_towards(sandbox, t_x, t_r)
                # calculate the score and compare it with the best score so far
                score = self.score_board(sandbox)

                # check the next block's best move as well
                next_x_iter = self.get_target_x(sandbox)
                best_score2 = float("-inf")
                for r_2 in range(4):
                    for x_2 in range(next_x_iter[r_2]):
                        sandbox_next = sandbox.clone()
                        self.move_towards(sandbox_next, x_2, r_2)
                        score_next = self.score_board(sandbox_next)
                        if score_next > best_score2:
                            best_score2 = score_next

                if(score + best_score2 > best_score):
                    best_score = score + best_score2
                    best_action = (t_x, t_r)

        # discard block or drop bomb if no good moves available
        bomb_score = 0
        discard_score = 0 

        if best_score < -5000 and (board.discards_remaining > 0 or board.bombs_remaining > 0):
            discard_score = float("-inf")
            bomb_score = float("-inf")
            
            # Simulate discarding current piece and evaluating next piece placements
            if board.discards_remaining > 0:
                sandbox_discard = board.clone()
                sandbox_discard.discard()  # This gets rid of current piece, brings in next piece
                
                if sandbox_discard.falling is not None:
                    next_x_iter = self.get_target_x(sandbox_discard)
                    for t_r in range(4):
                        for t_x in range(next_x_iter[t_r]):
                            sandbox_test = sandbox_discard.clone()
                            self.move_towards(sandbox_test, t_x, t_r)
                            score_discard = self.score_board(sandbox_test)
                            if score_discard > discard_score:
                                discard_score = score_discard
            
            # Simulate bomb at each column position
            if board.bombs_remaining > 0:
                for bomb_x in range(board.width):
                    sandbox_bomb = board.clone()
                    try:
                        # Position the falling piece at bomb_x, then use bomb
                        x_diff = bomb_x - sandbox_bomb.falling.left
                        for _ in range(abs(x_diff)):
                            if x_diff > 0:
                                sandbox_bomb.move(Direction.Right)
                            else:
                                sandbox_bomb.move(Direction.Left)
                        
                        sandbox_bomb.bomb()  # Replace current piece with bomb
                        score_bomb = self.score_board(sandbox_bomb)
                        if score_bomb > bomb_score:
                            bomb_score = score_bomb
                    except:
                        continue
            
            # Choose best option
            if discard_score > best_score and discard_score >= bomb_score:
                yield Action.Discard
                return
            elif bomb_score > best_score:
                yield Action.Bomb
                return

        if best_action == (None, None):
            return  # or yield Action.Nothing / safe fallback
        
        if self.DEBUG:
            print("Best action: ", best_action[0], best_action[1], " with score: ", best_score)        
        

        # potentially save 3 moves with the == 3 check 
        if best_action[1] == 3:
            yield Rotation.Anticlockwise
        else:
            for _ in range(best_action[1]):
                yield Rotation.Clockwise
    
        # move to the best x
        x_diff = best_action[0] - board.falling.left
        while (x_diff != 0 ):
            if (x_diff > 0): 
                yield Direction.Right
                x_diff -= 1 
            elif x_diff < 0: 
                yield Direction.Left
                x_diff += 1
        if self.DEBUG:
            print("Game Board: ")
            self.print_board(board)
        
        yield Direction.Drop


        

SelectedPlayer = RandomPlayer
