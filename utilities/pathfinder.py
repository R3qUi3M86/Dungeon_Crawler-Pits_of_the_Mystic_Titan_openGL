import random
from pathfinding.core.grid import Grid
from pathfinding.finder.a_star import AStarFinder
from utilities import entity_manager

class SharedGrid(Grid):
    """A pathfinding grid that remembers the cells a search touched, so cleanup resets only those."""
    def __init__(self, matrix):
        super().__init__(matrix=matrix)
        self.touched = []

    def neighbors(self, node, *args, **kwargs):
        nodes = super().neighbors(node, *args, **kwargs)  #A* writes only to its start node and to these
        self.touched += nodes
        return nodes

    def cleanup(self):
        for node in self.touched:
            node.cleanup()
        self.touched = []

#One grid per pathfinding matrix of the floor (walkers, flyers), shared by every monster: [(matrix, grid)]. Built on the
#first search, not with the first monster: solid decor changes the matrices after they are painted
shared_grids = []

def drop_grids():
    """The floor gets new matrices (level_painter.generate_pathfinding_matrix)."""
    shared_grids.clear()

def get_grid(matrix):
    for grid_matrix, grid in shared_grids:
        if grid_matrix is matrix:
            return grid
    grid = SharedGrid(matrix)
    shared_grids.append((matrix, grid))
    return grid

def update_grids(tiles):
    """Bring the grids up to date with matrix cells that changed. The weight too: A* multiplies the step cost by it. A grid
    that isn't built yet will read the changed matrix anyway."""
    for matrix, grid in shared_grids:
        for row, col in tiles:
            node = grid.node(col, row)
            node.weight = matrix[row][col]
            node.walkable = matrix[row][col] == 1

class Pathfinder:
    def __init__(self, matrix, monster_tile_index):
        
        self.position = 0,0
        self.monster_tile_index = monster_tile_index
        self.matrix = matrix
        self.finder = AStarFinder()
        self.path = []
        self.points = []
    
    def create_path(self):
        grid = get_grid(self.matrix)
        start_grid = grid.node(self.monster_tile_index[1], self.monster_tile_index[0])
        end_grid = None
        
        if self.matrix[entity_manager.hero.tile_index[0]][entity_manager.hero.tile_index[1]] == 0:
            new_end_tile_index = self.get_alternative_tile()
            if new_end_tile_index is None:
                self.path = []
                return
            end_grid = grid.node(new_end_tile_index[1], new_end_tile_index[0])
        else:
            end_grid = grid.node(entity_manager.hero.tile_index[1], entity_manager.hero.tile_index[0])
        
        grid.touched.append(start_grid)
        try:
            self.path, _ = self.finder.find_path(start_grid, end_grid, grid)
            #print(grid.grid_str(self.path, start_grid, end_grid))
        finally:
            grid.cleanup()  #the next monster searches the same grid

    def get_alternative_tile(self):
        potential_tile_indices = [(entity_manager.hero.tile_index[0],entity_manager.hero.tile_index[1]-1),
                                  (entity_manager.hero.tile_index[0],entity_manager.hero.tile_index[1]+1),
                                  (entity_manager.hero.tile_index[0]-1,entity_manager.hero.tile_index[1]),
                                  (entity_manager.hero.tile_index[0]+1,entity_manager.hero.tile_index[1])]
        
        fitered_tile_indices = []

        for tile_index in potential_tile_indices:
            if self.matrix[tile_index[0]][tile_index[1]] == 1:
                fitered_tile_indices.append(tile_index)

        if not fitered_tile_indices:
            return None
        return random.choice(fitered_tile_indices)