import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import base64
import io
import json
from utils.data_handler import DataHandler
from utils.chart_generator import ChartGenerator
from utils.export_handler import ExportHandler

# Page configuration for mobile optimization
st.set_page_config(page_title="Design Data Tool by Sheshu",
                   page_icon="📊",
                   layout="wide",
                   initial_sidebar_state="collapsed")


# Load custom CSS for mobile optimization
def load_css():
    with open('style.css') as f:
        st.markdown(f'<style>{f.read()}</style>', unsafe_allow_html=True)


load_css()

# Initialize session state
if 'data' not in st.session_state:
    st.session_state.data = None
if 'current_chart' not in st.session_state:
    st.session_state.current_chart = None
if 'chart_config' not in st.session_state:
    st.session_state.chart_config = {}

# Initialize utility classes
data_handler = DataHandler()
chart_generator = ChartGenerator()
export_handler = ExportHandler()

# Main app header
st.markdown("""
<div class="header-container">
    <h1 class="main-title">📊 Design Data Viz</h1>
    <p class="subtitle">Create beautiful, shareable visualizations on the go</p>
</div>
""",
            unsafe_allow_html=True)

# Mobile-optimized tabs
tab1, tab2, tab3, tab4 = st.tabs(
    ["📤 Upload", "📊 Visualize", "🎨 Customize", "📤 Export"])

with tab1:
    st.header("Upload Your Data")

    # Option to use sample data or upload file
    data_option = st.radio("Choose data source:",
                           ["📤 Upload your file", "📊 Use sample data"],
                           horizontal=True)

    if data_option == "📤 Upload your file":
        # File upload with drag and drop
        uploaded_file = st.file_uploader(
            "Choose a CSV or Excel file",
            type=['csv', 'xlsx', 'xls'],
            help="Drag and drop your file here or click to browse",
            accept_multiple_files=False)
    else:
        uploaded_file = None
        # Create sample data
        if st.button("Load Sample Data",
                     type="primary",
                     use_container_width=True):
            import numpy as np

            # Create sample sales data
            np.random.seed(42)
            sample_data = {
                'Month': [
                    'Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug',
                    'Sep', 'Oct', 'Nov', 'Dec'
                ],
                'Sales':
                np.random.randint(1000, 5000, 12),
                'Expenses':
                np.random.randint(500, 2000, 12),
                'Profit':
                lambda x: x['Sales'] - x['Expenses'],
                'Region':
                np.random.choice(['North', 'South', 'East', 'West'], 12),
                'Product_Category':
                np.random.choice(['Electronics', 'Clothing', 'Books', 'Food'],
                                 12)
            }

            df = pd.DataFrame(sample_data)
            df['Profit'] = df['Sales'] - df['Expenses']

            st.session_state.data = df
            st.success("✅ Sample data loaded successfully!")
            st.rerun()

    if uploaded_file is not None:
        try:
            # Add a progress indicator
            with st.spinner("Processing your file..."):
                # Process the uploaded file
                df = data_handler.process_file(uploaded_file)
                st.session_state.data = df

            st.success(
                f"✅ File uploaded successfully! {len(df)} rows, {len(df.columns)} columns"
            )

        except Exception as e:
            st.error(f"❌ Error processing file: {str(e)}")
            st.info(
                "💡 Try uploading a smaller file (under 200MB) or check if your file is corrupted."
            )

            # Clear the session state if there was an error
            if 'data' in st.session_state:
                del st.session_state.data

    # Show data preview if data exists (from upload or sample)
    if st.session_state.data is not None:
        # Data preview section
        st.subheader("Data Preview")

        # Mobile-optimized data display
        col1, col2 = st.columns([2, 1])

        with col1:
            st.dataframe(st.session_state.data.head(10),
                         use_container_width=True,
                         height=300)

        with col2:
            st.write("**Column Info:**")
            for col in st.session_state.data.columns:
                dtype = str(st.session_state.data[col].dtype)
                st.write(f"• {col}: {dtype}")

with tab2:
    if st.session_state.data is not None:
        st.header("Create Visualization")

        df = st.session_state.data

        # Chart type selection
        chart_types = {
            "Bar Chart": "bar",
            "Line Chart": "line",
            "Scatter Plot": "scatter",
            "Pie Chart": "pie",
            "Heatmap": "heatmap",
            "Histogram": "histogram"
        }

        selected_chart = st.selectbox("Select Chart Type",
                                      options=list(chart_types.keys()),
                                      key="chart_type")

        # Dynamic column selection based on chart type
        chart_type = chart_types[selected_chart]

        # Initialize variables to avoid unbound errors
        x_column = None
        y_column = None
        values_col = None
        names_col = None
        selected_cols = []
        hist_column = None

        if chart_type in ["bar", "line", "scatter"]:
            col1, col2 = st.columns(2)
            with col1:
                x_column = st.selectbox("X-axis", df.columns, key="x_axis")
            with col2:
                y_column = st.selectbox(
                    "Y-axis",
                    df.select_dtypes(include=['number']).columns,
                    key="y_axis")

        elif chart_type == "pie":
            col1, col2 = st.columns(2)
            with col1:
                values_col = st.selectbox(
                    "Values",
                    df.select_dtypes(include=['number']).columns,
                    key="pie_values")
            with col2:
                names_col = st.selectbox("Labels", df.columns, key="pie_names")

        elif chart_type == "heatmap":
            numeric_cols = df.select_dtypes(
                include=['number']).columns.tolist()
            selected_cols = st.multiselect("Select columns for heatmap",
                                           numeric_cols,
                                           default=numeric_cols[:5])

        elif chart_type == "histogram":
            hist_column = st.selectbox(
                "Column",
                df.select_dtypes(include=['number']).columns,
                key="hist_col")

        # Generate chart button
        if st.button("Generate Chart",
                     type="primary",
                     use_container_width=True):
            try:
                # Create chart configuration
                config = {'chart_type': chart_type, 'data': df}

                if chart_type in ["bar", "line", "scatter"]:
                    config.update({'x': x_column, 'y': y_column})
                elif chart_type == "pie":
                    config.update({'values': values_col, 'names': names_col})
                elif chart_type == "heatmap":
                    config.update({'columns': selected_cols})
                elif chart_type == "histogram":
                    config.update({'column': hist_column})

                # Generate chart
                chart = chart_generator.create_chart(config)
                st.session_state.current_chart = chart
                st.session_state.chart_config = config

                # Display chart
                st.plotly_chart(chart,
                                use_container_width=True,
                                config={'displayModeBar': False})

            except Exception as e:
                st.error(f"❌ Error creating chart: {str(e)}")
    else:
        st.info("👆 Please upload data first in the Upload tab")

with tab3:
    if st.session_state.current_chart is not None:
        st.header("Customize Your Chart")

        # Color palette selection
        color_palettes = {
            "Viridis": px.colors.sequential.Viridis,
            "Plasma": px.colors.sequential.Plasma,
            "Blues": px.colors.sequential.Blues,
            "Reds": px.colors.sequential.Reds,
            "Greens": px.colors.sequential.Greens,
            "Rainbow": px.colors.qualitative.Set3,
            "Pastel": px.colors.qualitative.Pastel,
            "Bold": px.colors.qualitative.Bold
        }

        selected_palette = st.selectbox("Color Palette",
                                        list(color_palettes.keys()))

        # Chart customization options
        col1, col2 = st.columns(2)

        with col1:
            chart_title = st.text_input("Chart Title",
                                        value="My Visualization")
            x_axis_title = st.text_input("X-axis Title", value="X-axis")

        with col2:
            y_axis_title = st.text_input("Y-axis Title", value="Y-axis")
            show_legend = st.checkbox("Show Legend", value=True)

        # Theme selection
        theme = st.selectbox("Theme",
                             ["plotly_white", "plotly_dark", "simple_white"])

        # Apply customizations button
        if st.button("Apply Customizations",
                     type="primary",
                     use_container_width=True):
            try:
                # Update chart with customizations
                config = st.session_state.chart_config.copy()
                config.update({
                    'color_palette': color_palettes[selected_palette],
                    'title': chart_title,
                    'x_title': x_axis_title,
                    'y_title': y_axis_title,
                    'show_legend': show_legend,
                    'theme': theme
                })

                # Regenerate chart with customizations
                chart = chart_generator.create_chart(config)
                st.session_state.current_chart = chart

                # Display updated chart
                st.plotly_chart(chart,
                                use_container_width=True,
                                config={'displayModeBar': False})

                st.success("✅ Chart updated successfully!")

            except Exception as e:
                st.error(f"❌ Error updating chart: {str(e)}")
    else:
        st.info("👆 Please create a chart first in the Visualize tab")

with tab4:
    if st.session_state.current_chart is not None:
        st.header("Export & Share")

        # Export options
        col1, col2 = st.columns(2)

        with col1:
            st.subheader("📱 Quick Actions")

            # PNG export
            if st.button("📷 Download as PNG", use_container_width=True):
                png_data = export_handler.export_png(
                    st.session_state.current_chart)
                st.download_button(label="💾 Save PNG",
                                   data=png_data,
                                   file_name="visualization.png",
                                   mime="image/png",
                                   use_container_width=True)

            # SVG export
            if st.button("🎨 Download as SVG", use_container_width=True):
                svg_data = export_handler.export_svg(
                    st.session_state.current_chart)
                st.download_button(label="💾 Save SVG",
                                   data=svg_data,
                                   file_name="visualization.svg",
                                   mime="image/svg+xml",
                                   use_container_width=True)

        with col2:
            st.subheader("🔗 Share")

            # Generate shareable URL
            if st.button("🌐 Generate Share URL", use_container_width=True):
                # Create shareable configuration
                share_config = {
                    'chart_config': st.session_state.chart_config,
                    'data_sample': st.session_state.data.head(100).to_dict()
                    if st.session_state.data is not None else {
                    }  # Limit data size
                }

                # Encode configuration
                encoded_config = base64.b64encode(
                    json.dumps(share_config).encode()).decode()

                # Generate URL (in production, this would be a proper sharing service)
                share_url = f"https://your-app-domain.com/?share={encoded_config}"

                st.text_area("Shareable URL",
                             value=share_url,
                             height=100,
                             help="Copy this URL to share your visualization")

                st.info(
                    "💡 Tip: This URL contains your chart configuration and a sample of your data"
                )

        # Chart preview
        st.subheader("📊 Final Preview")
        st.plotly_chart(st.session_state.current_chart,
                        use_container_width=True)

    else:
        st.info("👆 Please create a chart first in the Visualize tab")

# Mobile-optimized footer
st.markdown("""
<div class="footer">
    <p>Built with ❤️ for researchers on the go by Sheshu</p>
</div>
""",
            unsafe_allow_html=True)

# Handle URL sharing (basic implementation)
query_params = st.query_params
if 'share' in query_params:
    try:
        encoded_config = query_params['share'][0]
        share_config = json.loads(base64.b64decode(encoded_config).decode())

        # Load shared data and configuration
        if 'data_sample' in share_config and 'chart_config' in share_config:
            shared_data = pd.DataFrame(share_config['data_sample'])
            st.session_state.data = shared_data

            # Recreate chart from shared configuration
            chart_config = share_config['chart_config']
            chart_config['data'] = shared_data
            chart = chart_generator.create_chart(chart_config)
            st.session_state.current_chart = chart
            st.session_state.chart_config = chart_config

            st.success("✅ Shared visualization loaded!")
            st.rerun()

    except Exception as e:
        st.error(f"❌ Error loading shared visualization: {str(e)}")
