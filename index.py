from flask import Flask, render_template, request, jsonify
import numpy as np

app = Flask(__name__)

def compute_distance_matrix(points):
    n = len(points)
    dist_matrix = np.zeros((n, n))
    for i in range(n):
        for j in range(n):
            if i != j:
                dx = points[i][0] - points[j][0]
                dy = points[i][1] - points[j][1]
                dist = np.sqrt(dx**2 + dy**2) * 1.2  # Road distance factor
                dist_matrix[i][j] = dist
    return dist_matrix

def tsp_dp(graph):
    n = len(graph)
    dp = [[(float('inf'), None)] * (1 << n) for _ in range(n)]
    dp[0][1] = (0, None)  # (cost, previous city)
    
    for mask in range(1 << n):
        for u in range(n):
            if mask & (1 << u):
                current_cost, _ = dp[u][mask]
                for v in range(n):
                    if not (mask & (1 << v)):
                        new_mask = mask | (1 << v)
                        new_cost = current_cost + graph[u][v]
                        if new_cost < dp[v][new_mask][0]:
                            dp[v][new_mask] = (new_cost, u)
    
    min_cost = float('inf')
    last_city = -1
    for i in range(n):
        total_cost = dp[i][(1 << n) - 1][0] + graph[i][0]
        if total_cost < min_cost:
            min_cost = total_cost
            last_city = i
    
    path = []
    mask = (1 << n) - 1
    current_city = last_city
    while current_city is not None:
        path.append(current_city)
        prev_cost, prev_city = dp[current_city][mask]
        mask ^= (1 << current_city)
        current_city = prev_city
    
    path.reverse()
    path.append(0)
    return min_cost, path

@app.route('/', methods=['GET', 'POST'])
def index():
    if request.method == 'POST':
        data = request.get_json()
        deliveries = data.get('deliveries', [])
        max_autonomy = data.get('max_autonomy', 0)
        max_weight = data.get('max_weight', 0)
        
        total_weight = sum(d['weight'] for d in deliveries)
        if total_weight > max_weight:
            return jsonify({'error': 'Total weight exceeds drone capacity'}), 400
        
        points = [(0, 0)] + [(d['x'], d['y']) for d in deliveries]
        dist_matrix = compute_distance_matrix(points)
        
        try:
            min_distance, route = tsp_dp(dist_matrix)
        except Exception as e:
            return jsonify({'error': str(e)}), 500
        
        if min_distance > max_autonomy:
            return jsonify({'error': 'Route exceeds drone autonomy'}), 400
        
        route_names = ['Depot' if i == 0 else f'Delivery {i}' for i in route]
        return jsonify({
            'total_distance': round(min_distance, 2),
            'route': route_names
        })
    
    return render_template('index.html')

if __name__ == '__main__':
    app.run(debug=True)
