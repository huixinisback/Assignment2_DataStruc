import streamlit as st
import networkx as nx
import pandas as pd
import plotly.graph_objects as go
import random
import itertools
from streamlit_plotly_events import plotly_events
import numpy as np

# ==========================================
# 1. DATA & GRAPH ENGINE
# ==========================================
@st.cache_data
def generate_population(num_people=100):
    """
    HOLISTIC TEST DATASET + RANDOMIZED POPULATION
    Base User: Alice Smith (Uni: SUTD, Major: Design, Company: Shopee)
    """
    first_names = ["Alice", "Bob", "Charlie", "David", "Eve", "Frank", "Grace", "Heidi", "Ivan", "Judy", "Kevin", "Liam", "Mia", "Noah", "Olivia"]
    last_names = ["Smith", "Tan", "Lee", "Chen", "Wong", "Ng", "Gomez", "Kim", "Patel"]
    unique_names = [f"{f} {l}" for f, l in itertools.product(first_names, last_names)][:num_people]

    universities = ["SUTD", "SIT", "NUS", "NTU", "SMU", "None"]
    majors = ["Design", "Computer Science", "Software Engineering", "Mechanical Engineering", "Business"]
    companies = ["Shopee", "Google", "Meta", "GovTech", "Grab", "Startup", "Unemployed"]

    # 1. Generate the random population
    pop = {name: {
        "Age": random.randint(19, 35),
        "University": random.choice(universities),
        "Major": random.choice(majors),
        "Company": random.choice(companies)
    } for name in unique_names}

    # ==========================================
    # 2. HOLISTIC TEST SUITE INJECTION
    # ==========================================
    
    # PILLAR 1: CORE LOGIC
    if "Alice Smith" in pop: # The Base
        pop["Alice Smith"] = {"Age": 23, "University": "SUTD", "Major": "Design", "Company": "Shopee"}
    if "Bob Tan" in pop: # Strong Direct (0.3 SUTD + 0.5 Shopee = 0.8)
        pop["Bob Tan"] = {"Age": 24, "University": "SUTD", "Major": "Computer Science", "Company": "Shopee"}
    if "Charlie Lee" in pop: # Perfect Direct (0.3 + 0.2 + 0.5 = 1.0)
        pop["Charlie Lee"] = {"Age": 23, "University": "SUTD", "Major": "Design", "Company": "Shopee"}

    # PILLAR 2: TIE-BREAKER (RWR vs KATZ)
    if "David Chen" in pop: # The Hub (Shares 0.5 Shopee with Alice)
        pop["David Chen"] = {"Age": 22, "University": "NUS", "Major": "Business", "Company": "Shopee"}
    if "Eve Wong" in pop: # Tie A (Shares 0.3 NUS + 0.2 Business = 0.5 with David)
        pop["Eve Wong"] = {"Age": 23, "University": "NUS", "Major": "Business", "Company": "Google"}
    if "Frank Ng" in pop: # Tie B (Shares 0.3 NUS + 0.2 Business = 0.5 with David)
        pop["Frank Ng"] = {"Age": 25, "University": "NUS", "Major": "Business", "Company": "Meta"}
    if "Grace Gomez" in pop: # Katz Boost for Eve (Shares 1.0 with Eve, giving Eve higher Global Influence)
        pop["Grace Gomez"] = {"Age": 26, "University": "NUS", "Major": "Business", "Company": "Google"}

    # PILLAR 3: OUTLIER HANDLING
    if "Heidi Kim" in pop: # The Outlier (Only shares Mechanical Engineering 0.2)
        pop["Heidi Kim"] = {"Age": 21, "University": "SIM", "Major": "Mechanical Engineering", "Company": "ABC"}
    if "Ivan Patel" in pop: # The Outlier (Only shares SIT 0.3, works at Startup-NULL)
        pop["Ivan Patel"] = {"Age": 24, "University": "SIT", "Major": "Computer Science", "Company": "Startup"}

    # PILLAR 4: NULL FILTERS (UNEMPLOYED / STARTUP)
    if "Judy Smith" in pop: # Filter A
        pop["Judy Smith"] = {"Age": 28, "University": "NTU", "Major": "Software Engineering", "Company": "Unemployed"}
    if "Kevin Tan" in pop: # Filter B
        pop["Kevin Tan"] = {"Age": 22, "University": "SMU", "Major": "Software Engineering", "Company": "Startup"}

    return pop

@st.cache_resource
def build_social_graph(population):
    G = nx.Graph()
    for person, attrs in population.items():
        G.add_node(person, **attrs)

    nodes = list(G.nodes())
    potential_sub_threshold_edges = []

    # Pass 1: Build standard edges (>= 0.5) and catalog sub-threshold edges
    for i in range(len(nodes)):
        for j in range(i + 1, len(nodes)):
            p1, p2 = nodes[i], nodes[j]
            p1_a, p2_a = population[p1], population[p2]
            
            weight = 0.0
            links = []

            if p1_a["University"] == p2_a["University"] and p1_a["University"] != "None":
                weight += 0.3
                links.append(f"Uni ({p1_a['University']})")
            if p1_a["Major"] == p2_a["Major"]:
                weight += 0.2
                links.append(f"Major ({p1_a['Major']})")
            if p1_a["Company"] == p2_a["Company"] and p1_a["Company"] not in ["Unemployed", "Startup"]:
                weight += 0.5
                links.append(f"Work ({p1_a['Company']})")

            if weight >= 0.5:
                G.add_edge(p1, p2, weight=round(weight, 2), linked_by=", ".join(links))
            elif weight > 0.0:
                potential_sub_threshold_edges.append((p1, p2, weight, links))

    # Pass 2: Outlier Handling (Connect isolated nodes to their best sub-threshold match)
    for node in G.nodes():
        if G.degree(node) == 0:
            # Find all potential edges involving this isolated node
            node_edges = [e for e in potential_sub_threshold_edges if e[0] == node or e[1] == node]
            if node_edges:
                # Find the edge with the highest weight
                best_edge = max(node_edges, key=lambda x: x[2])
                p1, p2, best_weight, best_links = best_edge
                
                # Add it with an outlier tag
                linked_reason = ", ".join(best_links) + " (Outlier Exception)"
                G.add_edge(p1, p2, weight=round(best_weight, 2), linked_by=linked_reason)

    return G

def get_recommendations(G, user, katz_scores, top_n=5):
    """Recommends friends based on a Random Walk with Restart (Personalized PageRank)."""
    if user not in G:
        return []
        
    # --- IMPLEMENTING THE RANDOM WALK ---
    personalization_dict = {n: 0.0 for n in G.nodes()}
    personalization_dict[user] = 1.0
    
    # Run the random walk using NetworkX's PageRank algorithm
    rw_scores = nx.pagerank(G, alpha=0.85, personalization=personalization_dict, weight='weight')
        
    direct_friends = set(G.neighbors(user))
    recommendations = {}
    
    for friend in direct_friends:
        for fof in G.neighbors(friend):
            if fof != user and fof not in direct_friends:
                if fof not in recommendations:
                    recommendations[fof] = {
                        "mutual_friends": [], 
                        "rw_score": rw_scores[fof],
                        "katz": katz_scores[fof]
                    }
                
                if friend not in recommendations[fof]["mutual_friends"]:
                    recommendations[fof]["mutual_friends"].append(friend)
                
    # Sort by: 1. Random Walk Score, 2. Katz Score as tie-breaker
    sorted_recs = sorted(
        recommendations.items(), 
        key=lambda x: (x[1]["rw_score"], x[1]["katz"]), 
        reverse=True
    )
    
    return sorted_recs[:top_n]

# ==========================================
# 2. 3D VISUALIZATION
# ==========================================
def get_network_fig(G, highlight_node=None):
    pos = nx.spring_layout(G, dim=3, seed=42, k=0.5)

    edge_x, edge_y, edge_z = [], [], []
    for edge in G.edges():
        x0, y0, z0 = pos[edge[0]]
        x1, y1, z1 = pos[edge[1]]
        edge_x.extend([x0, x1, None])
        edge_y.extend([y0, y1, None])
        edge_z.extend([z0, z1, None])

    edge_trace = go.Scatter3d(
        x=edge_x, y=edge_y, z=edge_z,
        line=dict(width=1, color='#888'),
        hoverinfo='none', mode='lines', showlegend=False
    )

    node_x, node_y, node_z, node_color, node_size, node_names = [], [], [], [], [], []

    for node in G.nodes():
        x, y, z = pos[node]
        node_x.append(x)
        node_y.append(y)
        node_z.append(z)
        node_names.append(node)

        if highlight_node and node == highlight_node:
            node_color.append('red')
            node_size.append(12)
        elif highlight_node and node in G.neighbors(highlight_node):
            node_color.append('orange')
            node_size.append(8)
        else:
            node_color.append('lightblue')
            node_size.append(5)

    node_trace = go.Scatter3d(
        x=node_x, y=node_y, z=node_z,
        mode='markers', hoverinfo='text', text=node_names,
        marker=dict(color=node_color, size=node_size, opacity=0.9, line=dict(width=1, color='black'))
    )

    fig = go.Figure(data=[edge_trace, node_trace])
    fig.update_layout(
        height=700, margin=dict(l=0, r=0, b=0, t=0),
        scene=dict(xaxis=dict(visible=False), yaxis=dict(visible=False), zaxis=dict(visible=False)),
        uirevision='constant'
    )
    return fig, node_names

# ==========================================
# 3. MAIN UI
# ==========================================
st.set_page_config(layout="wide", page_title="Networking Simulator")

if 'selected_user' not in st.session_state:
    st.session_state.selected_user = "Alice Smith"

population = generate_population(100)
social_graph = build_social_graph(population)

# --- DYNAMIC KATZ CENTRALITY FIX ---
A = nx.adjacency_matrix(social_graph, weight='weight')
eigenvalues = np.linalg.eigvals(A.toarray())
max_eigenvalue = max(eigenvalues.real)
safe_alpha = (1.0 / max_eigenvalue) * 0.9 if max_eigenvalue > 0 else 0.1
katz_scores = nx.katz_centrality_numpy(social_graph, alpha=safe_alpha, weight='weight')

col1, col2 = st.columns([3, 1])

with col1:
    st.subheader(f"3D Interactive Connection Map: {st.session_state.selected_user}")

    fig, node_names_list = get_network_fig(social_graph, st.session_state.selected_user)
    selected_points = plotly_events(fig, click_event=True, hover_event=False, override_height=700)

    if selected_points:
        point_index = selected_points[0]['pointNumber']
        if point_index < len(node_names_list):
            clicked_name = node_names_list[point_index]
            if clicked_name != st.session_state.selected_user:
                st.session_state.selected_user = clicked_name
                st.rerun()

with col2:
    st.subheader("Profile Details")
    user = st.session_state.selected_user
    data = population[user]

    st.markdown(f"**Name:** {user}")
    st.markdown(f"**Age:** {data['Age']}")
    st.markdown(f"**University:** {data['University']}")
    st.markdown(f"**Major:** {data['Major']}")
    st.markdown(f"**Company:** {data['Company']}")

    st.divider()
    all_keys = list(population.keys())
    new_selection = st.selectbox("Search/Select Individual:", options=all_keys,
                                 index=all_keys.index(user) if user in all_keys else 0)
    if new_selection != st.session_state.selected_user:
        st.session_state.selected_user = new_selection
        st.rerun()
        
    st.divider()
    st.markdown("### 🤝 Suggested Friends")
    st.caption(f"People You May Know (for {user})")
    
    recommendations = get_recommendations(social_graph, user, katz_scores, top_n=5)
    
    if recommendations:
        for rank, (name, metrics) in enumerate(recommendations, 1):
            st.write(f"**{rank}. {name}**")
            st.caption(f"↳ Random Walk Score: `{metrics['rw_score']:.4f}`")
            
            mutual_list = metrics['mutual_friends']
            mutual_count = len(mutual_list)
            dropdown_label = f"👥 {mutual_count} Mutual Friend{'s' if mutual_count > 1 else ''}"
            
            with st.expander(dropdown_label):
                for mf in mutual_list:
                    st.write(f"- {mf}")
    else:
        st.info("No new recommendations available at this time.")

    st.divider()
    st.markdown("### 🏆 Global Top 5 Influencers")
    st.caption("Ranked by Katz Centrality")
    top_5 = sorted(katz_scores.items(), key=lambda x: x[1], reverse=True)[:5]
    for rank, (name, score) in enumerate(top_5, 1):
        st.write(f"**{rank}.** {name} *(Score: {score:.4f})*")

# ==========================================
# 4. CONNECTION TABLE (FULL PATH TRACKING)
# ==========================================
st.divider()
st.subheader(f"🔗 Detailed Connection Pathway for {st.session_state.selected_user}")

try:
    lengths = nx.single_source_shortest_path_length(social_graph, st.session_state.selected_user)
    paths = nx.single_source_shortest_path(social_graph, st.session_state.selected_user)

    table_data = []
    for target, degree in lengths.items():
        if degree == 0: continue

        full_path = paths[target]
        path_elements = []
        for i, person in enumerate(full_path[1:], start=1):
            suffix = "st" if i == 1 else "nd" if i == 2 else "rd" if i == 3 else "th"
            path_elements.append(f"{person} ({i}{suffix})")

        connection_chain = " ➔ ".join(path_elements)

        if degree == 1:
            edge_info = social_graph.get_edge_data(st.session_state.selected_user, target)
            reason = edge_info['linked_by']
            weight_val = edge_info['weight']
            weight_display = f"{weight_val:.2f}"
        else:
            reason = "Indirect Connection"
            path_strength = 1.0
            for i in range(len(full_path) - 1):
                node_a = full_path[i]
                node_b = full_path[i+1]
                path_strength *= social_graph[node_a][node_b]['weight']
            
            weight_val = path_strength
            weight_display = f"{weight_val:.3f} (Decayed)" 

        table_data.append({
            "Target Individual": target,
            "Degree": f"{degree}°",
            "Full Connection Pathway": connection_chain,
            "Shared Traits (1st Degree)": reason,
            "Strength": weight_display,
            "sort_weight": weight_val
        })

    df_conn = pd.DataFrame(table_data)
    df_conn['deg_int'] = df_conn['Degree'].str.extract(r'(\d+)').astype(int)
    df_conn = df_conn.sort_values(by=["deg_int", "sort_weight"], ascending=[True, False]).drop(columns=['deg_int', 'sort_weight'])

    st.dataframe(df_conn, width='stretch', hide_index=True)

except Exception as e:
    st.info("No connections found for this individual.")