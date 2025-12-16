from flask import Flask, render_template, request
import pandas as pd
import plotly.graph_objs as go
import plotly.offline as opy
import os

app = Flask(__name__)

# Load base USD data
csv_path = os.path.join(os.path.dirname(__file__), 'gold_data_usd.csv')
df = pd.read_csv(csv_path)

# Conversion
USD_TO_INR = 82
df['Price_INR'] = df['Price_USD'] * USD_TO_INR

@app.route('/', methods=['GET', 'POST'])
def index():
    predicted_price_usd = None
    predicted_price_inr = None
    input_year = None
    graph_df = df.copy()

    if request.method == 'POST':
        input_year = int(request.form['year'])

        # Predict USD price
        if input_year in df['Year'].values:
            predicted_price_usd = df.loc[df['Year'] == input_year, 'Price_USD'].values[0]
        elif input_year > df['Year'].max():
            # Project beyond range
            last_price = df['Price_USD'].iloc[-1]
            slope = (df['Price_USD'].iloc[-1] - df['Price_USD'].iloc[-2]) / \
                    (df['Year'].iloc[-1] - df['Year'].iloc[-2])
            predicted_price_usd = round(last_price + slope * (input_year - df['Year'].iloc[-1]), 2)
        else:
            # Interpolation
            before = df[df['Year'] < input_year].iloc[-1]
            after = df[df['Year'] > input_year].iloc[0]
            slope = (after['Price_USD'] - before['Price_USD']) / (after['Year'] - before['Year'])
            predicted_price_usd = round(before['Price_USD'] + slope * (input_year - before['Year']), 2)

        predicted_price_inr = round(predicted_price_usd * USD_TO_INR, 2)

        # Add predicted year to graph
        graph_df = pd.concat([graph_df, pd.DataFrame({'Year': [input_year], 'Price_USD': [predicted_price_usd], 'Price_INR': [predicted_price_inr]})], ignore_index=True)
        graph_df = graph_df.sort_values(by='Year')

    # Create graph
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=graph_df['Year'], y=graph_df['Price_USD'], mode='lines+markers', name='Price (USD)', marker=dict(size=8)))
    fig.add_trace(go.Scatter(x=graph_df['Year'], y=graph_df['Price_INR'], mode='lines+markers', name='Price (INR)', marker=dict(size=8)))

    if input_year:
        fig.add_trace(go.Scatter(
            x=[input_year], y=[predicted_price_usd],
            mode='markers+text', name='Predicted (USD)',
            marker=dict(color='blue', size=10),
            text=[f"${predicted_price_usd}"], textposition="top center"
        ))
        fig.add_trace(go.Scatter(
            x=[input_year], y=[predicted_price_inr],
            mode='markers+text', name='Predicted (INR)',
            marker=dict(color='green', size=10),
            text=[f"₹{predicted_price_inr}"], textposition="bottom center"
        ))

    fig.update_layout(
        title='Gold Price (USD & INR) with Prediction',
        xaxis_title='Year',
        yaxis_title='Price',
        hovermode='x unified'
    )

    graph_html = opy.plot(fig, auto_open=False, output_type='div')

    return render_template('index.html',
                           graph_html=graph_html,
                           predicted_price_usd=predicted_price_usd,
                           predicted_price_inr=predicted_price_inr,
                           input_year=input_year)

if __name__ == '__main__':
    app.run(debug=True)