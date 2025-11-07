from graphviz import Digraph

# створення графа
dot = Digraph('BFS_Wave', format='png')
dot.attr(rankdir='TB', size='8,10')

# Вузли
dot.node('A', 'Початок', shape='oval')
dot.node('B', 'Ініціалізація:\nvisited, parent, level_map, черга q', shape='ellipse')
dot.node('C', 'Додати start у q,\nvisited[start]=True,\nlevel_map[start]=0', shape='ellipse')
dot.node('D', 'Черга не порожня?', shape='diamond')
dot.node('E', 'Взяти v = q.popleft()', shape='ellipse')
dot.node('F', 'v == goal ?', shape='diamond')
dot.node('G', 'Повернути шлях,\nfound=True', shape='ellipse')
dot.node('H', 'Для кожного сусіда w', shape='ellipse')
dot.node('I', 'Якщо not visited[w]?', shape='diamond')
dot.node('J', 'Відмітити visited[w]=True,\nparent[w]=v,\nlevel_map[w]=level_map[v]+1,\nq.append(w)', shape='ellipse')
dot.node('K', 'Завершення:\nПовернути SearchResult', shape='ellipse')
dot.node('L', 'Кінець', shape='oval')

# Стрілки з підписами
dot.edge('A', 'B')
dot.edge('B', 'C')
dot.edge('C', 'D')

dot.edge('D', 'E', label='Так')
dot.edge('D', 'K', label='Ні')

dot.edge('E', 'F')
dot.edge('F', 'G', label='Так')
dot.edge('F', 'H', label='Ні')

dot.edge('H', 'I')
dot.edge('I', 'J', label='Так')
dot.edge('I', 'D', label='Ні')

dot.edge('J', 'D')

dot.edge('G', 'K')
dot.edge('K', 'L')  # ← додаємо зв’язок до кінця

# Збереження у файл
dot.render('bfs_wave_diagram', cleanup=True)
print("✅ Блок-схему збережено як bfs_wave_diagram.png")
