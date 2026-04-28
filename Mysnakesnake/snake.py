import pygame
import sys
import random
import time
from collections import deque

# 初始化 Pygame
pygame.init()

# 游戏常量
WIDTH, HEIGHT = 600, 600
GRID_SIZE = 20
GRID_WIDTH = WIDTH // GRID_SIZE
GRID_HEIGHT = HEIGHT // GRID_SIZE
FPS = 10

# 颜色定义
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
GREEN = (0, 255, 0)
RED = (255, 0, 0)
BLUE = (0, 0, 255)
GRAY = (100, 100, 100)

# 方向
UP = (0, -1)
DOWN = (0, 1)
LEFT = (-1, 0)
RIGHT = (1, 0)


class Snake:
    def __init__(self):
        self.reset()

    def reset(self):
        self.length = 3
        self.positions = [((GRID_WIDTH // 2), (GRID_HEIGHT // 2))]
        self.direction = random.choice([UP, DOWN, LEFT, RIGHT])
        self.score = 0
        self.grow_to = 3

    def get_head_position(self):
        return self.positions[0]

    def turn(self, point):
        if self.length > 1 and (point[0] * -1, point[1] * -1) == self.direction:
            return
        else:
            self.direction = point

    def move(self):
        head = self.get_head_position()
        x, y = self.direction
        new_x = (head[0] + x) % GRID_WIDTH
        new_y = (head[1] + y) % GRID_HEIGHT
        new_position = (new_x, new_y)

        if new_position in self.positions[1:]:
            self.reset()
        else:
            self.positions.insert(0, new_position)
            if len(self.positions) > self.grow_to:
                self.positions.pop()

    def draw(self, surface):
        for i, p in enumerate(self.positions):
            color = GREEN if i == 0 else BLUE  # 头部为绿色，身体为蓝色
            rect = pygame.Rect((p[0] * GRID_SIZE, p[1] * GRID_SIZE), (GRID_SIZE, GRID_SIZE))
            pygame.draw.rect(surface, color, rect)
            pygame.draw.rect(surface, BLACK, rect, 1)

    def grow(self):
        self.grow_to += 1
        self.score += 1


class Food:
    def __init__(self):
        self.position = (0, 0)
        self.randomize_position()

    def randomize_position(self):
        self.position = (random.randint(0, GRID_WIDTH - 1), random.randint(0, GRID_HEIGHT - 1))

    def draw(self, surface):
        rect = pygame.Rect((self.position[0] * GRID_SIZE, self.position[1] * GRID_SIZE), (GRID_SIZE, GRID_SIZE))
        pygame.draw.rect(surface, RED, rect)
        pygame.draw.rect(surface, BLACK, rect, 1)


class AutoSnakeGame:
    def __init__(self):
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption('《你听我说，有一只蛇在我电脑上爬》')
        self.clock = pygame.time.Clock()
        self.font = pygame.font.SysFont('arial', 20)

        self.snake = Snake()
        self.food = Food()

        # 确保食物不会出现在蛇身上
        while self.food.position in self.snake.positions:
            self.food.randomize_position()

    def find_path(self):
        """使用BFS算法找到从蛇头到食物的最短路径"""
        head = self.snake.get_head_position()
        food = self.food.position

        # 如果食物就在蛇头旁边，直接返回方向
        for direction in [UP, DOWN, LEFT, RIGHT]:
            next_pos = ((head[0] + direction[0]) % GRID_WIDTH, (head[1] + direction[1]) % GRID_HEIGHT)
            if next_pos == food:
                return direction

        # 使用BFS寻找路径
        queue = deque([(head, [])])
        visited = set([head])

        while queue:
            position, path = queue.popleft()

            for direction in [UP, DOWN, LEFT, RIGHT]:
                next_pos = ((position[0] + direction[0]) % GRID_WIDTH, (position[1] + direction[1]) % GRID_HEIGHT)

                # 如果找到食物，返回路径的第一个方向
                if next_pos == food:
                    if path:
                        return path[0]
                    else:
                        return direction

                # 如果位置有效且未被访问，加入队列
                if (next_pos not in visited and
                        next_pos not in self.snake.positions):
                    visited.add(next_pos)
                    queue.append((next_pos, path + [direction] if not path else path))

        # 如果没有找到路径，随机选择一个安全的方向
        safe_directions = []
        for direction in [UP, DOWN, LEFT, RIGHT]:
            next_pos = ((head[0] + direction[0]) % GRID_WIDTH, (head[1] + direction[1]) % GRID_HEIGHT)
            if next_pos not in self.snake.positions:
                safe_directions.append(direction)

        return random.choice(safe_directions) if safe_directions else self.snake.direction

    def run(self):
        while True:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        pygame.quit()
                        sys.exit()
                    # 手动控制（可选）
                    elif event.key == pygame.K_UP:
                        self.snake.turn(UP)
                    elif event.key == pygame.K_DOWN:
                        self.snake.turn(DOWN)
                    elif event.key == pygame.K_LEFT:
                        self.snake.turn(LEFT)
                    elif event.key == pygame.K_RIGHT:
                        self.snake.turn(RIGHT)

            # 自动寻找路径
            next_direction = self.find_path()
            self.snake.turn(next_direction)

            # 移动蛇
            self.snake.move()

            # 检查是否吃到食物
            if self.snake.get_head_position() == self.food.position:
                self.snake.grow()
                self.food.randomize_position()
                # 确保食物不会出现在蛇身上
                while self.food.position in self.snake.positions:
                    self.food.randomize_position()

            # 绘制游戏界面
            self.screen.fill(BLACK)

            # 绘制网格
            for x in range(0, WIDTH, GRID_SIZE):
                pygame.draw.line(self.screen, GRAY, (x, 0), (x, HEIGHT))
            for y in range(0, HEIGHT, GRID_SIZE):
                pygame.draw.line(self.screen, GRAY, (0, y), (WIDTH, y))

            # 绘制蛇和食物
            self.snake.draw(self.screen)
            self.food.draw(self.screen)

            # 显示分数
            score_text = self.font.render(f'scores: {self.snake.score}', True, WHITE)
            self.screen.blit(score_text, (5, 5))

            # 显示提示
            hint_text = self.font.render('Exit：esc', True, WHITE)
            self.screen.blit(hint_text, (WIDTH - 120, 5))

            pygame.display.update()
            self.clock.tick(FPS)


if __name__ == "__main__":
    game = AutoSnakeGame()
    game.run()